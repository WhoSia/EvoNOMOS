package main

import (
	"strings"
	"testing"
)

func TestParseRejectsInvalidSyntax(t *testing.T) {
	bad := []string{
		"print 'hello'\n",
		"try:\n    pass\nexcept ValueError, e:\n    pass\n",
		"raise ValueError, 'x'\n",
		"x = `value`\n",
		"def f((a, b)):\n    pass\n",
		"def f(*args, *kw):\n    pass\n",
		"def f(a=1, b):\n    pass\n",
		"def f(data=None, secret):\n    pass\n",
		"def f(,):\n    pass\n",
		"mode = 0600\n",
		"x = ur'text'\n",
		"from pkg import async\n",
		"x = '\\u12'\n",
		"x = '\\xZZ'\n",
		"if x:\n    a = 1\n  b = 2\n",
		"if x:\n\ta = 1\n        b = 2\n",
		"for i in range(3)\n    pass\n",
		"class C(Base)\n    pass\n",
		"def f():\nreturn 1\n",
		"False = 0\n",
		"x + y = 1\n",
		"import a import b\n",
		"x = (1, 2\n",
		"x = 'unterminated\n",
		"x = b'a' 'b'\n",
		"with open('f') as:\n    pass\n",
		"lambda: (yield)\nawait = 1\n",
		"x = 1 if 2\n",
		"assert\n",
	}
	for _, src := range bad {
		if got := Parse([]byte(src)); got != nil {
			t.Errorf("accepted invalid source: %q", src)
		}
	}
}

func TestParseEncodingAndLineEvents(t *testing.T) {
	latin := []byte("# -*- coding: latin-1 -*-\nname = \"caf\xe9\"\n")
	if Parse(latin) == nil {
		t.Error("latin-1 source rejected")
	}
	bom := append([]byte{0xEF, 0xBB, 0xBF}, []byte("x = 1\n")...)
	if Parse(bom) == nil {
		t.Error("utf-8-sig source rejected")
	}
	badUTF8 := []byte("x = \"\xff\xfe\"\n")
	if Parse(badUTF8) != nil {
		t.Error("invalid utf-8 accepted")
	}
	if Parse([]byte("x = 1\x00\n")) != nil {
		t.Error("null byte accepted")
	}
	good := []string{
		"x = 1; y = 2\n",
		"if x: y = 1; z = 2\n",
		"x = (1 +\n     2)\n",
		"x = 1 + \\\n    2\n",
		"@dec(\n    1,\n)\ndef f():\n    return [\n        i\n        for i in range(3)\n    ]\n",
		"s = '''multi\nline'''\n",
		"s = r'raw\\''\n",
		"x = f\"{a['k']}{b!r:>10}{c:{w}} nested {f'{x}'}\"\n",
		"class A: pass\n",
		"x = a[1:2:3, ..., :]\n",
		"async def f():\n    async with x as y:\n        await y\n",
		"async def g():\n    async for x in y:\n        pass\n",
		"def f(a, /, b, *, c=1, **kw):\n    pass\n",
		"with (a as x, b as y):\n    pass\n",
	}
	for _, src := range good {
		if Parse([]byte(src)) == nil {
			t.Errorf("rejected valid source: %q", strings.TrimSpace(src))
		}
	}
}
