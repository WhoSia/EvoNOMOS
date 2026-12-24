import sys
from pathlib import PureWindowsPath as W
p = W('//','a'); before = str(p / '/b')
hash(p)                      # only hashing, no str() by the caller
after = str(p / '/b')
print(sys.version.split()[0], repr(before), '->', repr(after), before == after)
