"""Retrospective transfer of the raw-token target selection idea in Click #3056.
Uses installed Click, not the historical PR checkout. No external side effects.
"""
import json
from importlib.metadata import version
from pathlib import Path
import click
from click.testing import CliRunner

CASES = [
    '--help', '--help alpha', 'alpha --help', 'beta --help',
    '--target alpha beta --help', '--target beta alpha --help',
    '--target=alpha beta --help', '--target alpha --help beta',
    '--target nowhere beta --help', '--target alpha --help',
    'alpha --verbose', '--verbose alpha', 'alpha --verbose --help',
    '--verbose alpha --help', '--target alpha beta', '--target beta alpha',
]

def replay(arm, argline):
    log = []
    class CaptureGroup(click.Group):
        def parse_args(self, ctx, args):
            ctx._witness_args = list(args)
            return super().parse_args(ctx, args)

    def help_callback(ctx, param, value):
        if not value or ctx.resilient_parsing:
            return
        target = ctx
        # Reimplement the PR's selection rule, not its whole callback or package.
        if arm == 'raw_scan' and ctx.allow_interspersed_args:
            for token in ctx._witness_args:
                if token.startswith('-') or token in ctx.help_option_names:
                    continue
                if not isinstance(target.command, click.Group):
                    break
                cmd = target.command.get_command(target, token)
                if cmd is not None:
                    target = click.Context(cmd, parent=target, info_name=token,
                                           allow_extra_args=True, allow_interspersed_args=True)
        click.echo(target.get_help(), color=ctx.color)
        ctx.exit()

    @click.group(cls=CaptureGroup, context_settings={
        'allow_interspersed_args': arm != 'strict',
    }, add_help_option=False, help='ROOT_MARKER')
    @click.option('--help', is_flag=True, is_eager=True, expose_value=False,
                  callback=help_callback)
    @click.option('--target')
    @click.option('--verbose', is_flag=True)
    def cli(target, verbose):
        log.append(['root', target, verbose])

    for name in ('alpha', 'beta'):
        def make_child(n):
            @cli.command(n, help=n.upper() + '_MARKER')
            @click.option('--verbose', is_flag=True)
            def child(verbose):
                log.append([n, verbose])
        make_child(name)

    result = CliRunner().invoke(cli, argline.split())
    markers = [n for n in ('ROOT', 'ALPHA', 'BETA') if n+'_MARKER' in [line.strip() for line in result.output.splitlines()]]
    return {'exit': result.exit_code, 'markers': markers, 'log': log,
            'output': result.output, 'error': type(result.exception).__name__ if result.exception else None}


def run():
    assert version('click') == '8.1.8'
    rows = [{'args': s, **{a: replay(a, s) for a in ('strict','interspersed','raw_scan')}} for s in CASES]
    def obs(r): return (r['exit'], r['markers'], r['log'])
    help_rows = [r for r in rows if '--help' in r['args'].split()]
    strict_match = {a: sum(obs(r[a]) == obs(r['strict']) for r in help_rows) for a in ('interspersed','raw_scan')}
    by = {r['args']: r for r in rows}
    assert by['alpha --help']['raw_scan']['markers'] == ['ALPHA']
    assert by['--help alpha']['strict']['markers'] == ['ROOT']
    assert by['--help alpha']['raw_scan']['markers'] == ['ALPHA']
    assert by['--target alpha beta --help']['strict']['markers'] == ['BETA']
    assert by['--target alpha beta --help']['raw_scan']['markers'] == ['ALPHA']
    assert by['--target=alpha beta --help']['raw_scan']['markers'] == ['BETA']
    return {'click':version('click'), 'cases':len(rows),'executions':len(rows)*3,
            'help_cases':len(help_rows),'strict_full_projection_matches':strict_match,
            'strict_help_target_matches':{a:sum((r[a]['exit'],r[a]['markers'])==(r['strict']['exit'],r['strict']['markers']) for r in help_rows) for a in ('interspersed','raw_scan')},'rows':rows}

if __name__ == '__main__':
    r = run()
    Path(__file__).with_name('results.json').write_text(json.dumps(r, indent=2)+'\n')
    print({k:v for k,v in r.items() if k!='rows'})
    for x in r['rows']:
        print(x['args'],[(a,x[a]['exit'],x[a]['markers'],x[a]['log']) for a in ('strict','interspersed','raw_scan')])
