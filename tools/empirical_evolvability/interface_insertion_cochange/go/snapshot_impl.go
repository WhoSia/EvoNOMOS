package main

import "strings"

// resolveImpl finds provider path -> interface paths from class base names.
func resolveImpl(info map[string]*FileInfo, order []string, resolved map[string]map[string]bind) map[string]map[string]bool {
	implOf := map[string]map[string]bool{}
	for _, path := range order {
		inf := info[path]
		if inf == nil {
			continue
		}
		local := resolved[path]
		for _, cls := range inf.Classes {
			for _, b := range cls.Bases {
				head, rest, hasDot := strings.Cut(b, ".")
				bd, ok := local[head]
				if !ok {
					continue
				}
				clsName := ""
				switch {
				case bd.hasOrig && bd.orig != "" && !hasDot:
					clsName = bd.orig
				case !bd.hasOrig && hasDot && !strings.Contains(rest, "."):
					clsName = rest
				}
				tinf := info[bd.tgt]
				if clsName != "" && tinf != nil && tinf.Ifaces[clsName] && bd.tgt != path {
					if implOf[path] == nil {
						implOf[path] = map[string]bool{}
					}
					implOf[path][bd.tgt] = true
				}
			}
		}
	}
	return implOf
}
