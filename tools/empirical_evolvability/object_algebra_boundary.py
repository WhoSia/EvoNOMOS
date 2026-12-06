"""Synthetic separate-compilation test of object-algebra extension boundaries.
Requires Python 3 and JDK; no external libraries or source checkout.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        empty = root / 'empty'
        empty.mkdir()
        stages = {}

        def compile_stage(name, sources, dependencies=(), succeeds=True):
            src = root / name / 'src'
            out = root / name / 'classes'
            src.mkdir(parents=True)
            out.mkdir()
            files = []
            for filename, code in sources.items():
                path = src / filename
                path.write_text(code, encoding='utf-8')
                files.append(str(path))
            cp = os.pathsep.join(str(stages[d]) for d in dependencies) or str(empty)
            run = subprocess.run(['javac', '-XDrawDiagnostics', '-implicit:none',
                                  '-sourcepath', str(empty), '-classpath', cp,
                                  '-d', str(out), *files], capture_output=True, text=True)
            assert (run.returncode == 0) == succeeds, (name, run.stderr)
            stages[name] = out
            return run.stderr.strip()

        compile_stage('base', {
            'Alg.java': 'public interface Alg<A> { A lit(int x); A add(A x,A y); }',
            'Eval.java': 'public class Eval implements Alg<Integer> { public Integer lit(int x){return x;} public Integer add(Integer x,Integer y){return x+y;} }',
            'Terms.java': 'public class Terms { public static <A> A sum(Alg<A> a){return a.add(a.lit(3),a.lit(4));} public static <A> A seven(Alg<A> a){return a.lit(7);} }',
        })
        compile_stage('variant', {
            'MulAlg.java': 'public interface MulAlg<A> extends Alg<A> { A mul(A x,A y); }',
            'MulEval.java': 'public class MulEval extends Eval implements MulAlg<Integer> { public Integer mul(Integer x,Integer y){return x*y;} }',
            'MulTerms.java': 'public class MulTerms { public static <A> A term(MulAlg<A> a){return a.mul(Terms.sum(a),a.lit(2));} }',
        }, ('base',))
        compile_stage('operation', {
            'Print.java': 'public class Print implements Alg<String> { public String lit(int x){return Integer.toString(x);} public String add(String x,String y){return "("+x+"+"+y+")";} }',
        }, ('base',))
        frozen = {p: hashlib.sha256(p.read_bytes()).hexdigest() for s in stages.values() for p in s.rglob('*.class')}
        deps = ('base', 'variant', 'operation')
        incompatible = compile_stage('missing_cross', {
            'Bad.java': 'class Bad { String x = MulTerms.term(new Print()); }',
        }, deps, False)
        missing_method = compile_stage('incomplete_bridge', {
            'BadBridge.java': 'class BadBridge extends Print implements MulAlg<String> {}',
        }, deps, False)
        compile_stage('bridge', {
            'MulPrint.java': 'public class MulPrint extends Print implements MulAlg<String> { public String mul(String x,String y){return "("+x+"*"+y+")";} }',
            'Run.java': 'public class Run { public static void main(String[] args){ if(Terms.sum(new Eval())!=7 || MulTerms.term(new MulEval())!=14 || !Terms.sum(new Print()).equals("(3+4)") || !MulTerms.term(new MulPrint()).equals("((3+4)*2)")) throw new AssertionError(); if(!Terms.sum(new Eval()).equals(Terms.seven(new Eval())) || Terms.sum(new Print()).equals(Terms.seven(new Print()))) throw new AssertionError(); System.out.println("cross-cell and information-loss witnesses passed"); } }',
        }, deps)
        run = subprocess.run(['java', '-cp', os.pathsep.join(str(stages[d]) for d in (*deps, 'bridge')), 'Run'], check=True, capture_output=True, text=True)
        assert all(hashlib.sha256(p.read_bytes()).hexdigest() == h for p,h in frozen.items())
        print(json.dumps({'javac': subprocess.check_output(['javac','-version'], text=True, stderr=subprocess.STDOUT).strip(), 'frozen_class_files': len(frozen), 'missing_cross': incompatible, 'missing_method': missing_method, 'runtime': run.stdout.strip()}, indent=2))


if __name__ == '__main__':
    main()
