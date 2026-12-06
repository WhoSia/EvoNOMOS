"""Regression witness for pluggy issue #733 on installed 1.6.0 only."""
import json
import pluggy

spec = pluggy.HookspecMarker('evo')
impl = pluggy.HookimplMarker('evo')


class Spec:
    @spec
    def a(self, x): pass

    @spec
    def z(self, x): pass


class Bad:
    @impl
    def a(self, x): return x + 1

    @impl
    def z(self, missing): return missing


def run():
    assert pluggy.__version__ == '1.6.0'
    pm = pluggy.PluginManager('evo')
    pm.add_hookspecs(Spec)
    plugin = Bad()

    def state():
        return dict(registered=pm.is_registered(plugin),
                    names=sorted(name for name, p in pm.list_name_plugin()),
                    a=pm.hook.a(x=10), z=pm.hook.z(x=10))

    before = state()
    try:
        pm.register(plugin, 'bad')
    except pluggy.PluginValidationError:
        pass
    else:
        raise AssertionError('validation must reject invalid signature')
    failed = state()
    assert before == dict(registered=False, names=[], a=[], z=[])
    assert failed == dict(registered=True, names=['bad'], a=[11], z=[])
    pm.unregister(plugin=plugin)
    cleaned = state()
    assert cleaned == before
    return dict(before=before, after_rejection=failed, after_unregister=cleaned)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
