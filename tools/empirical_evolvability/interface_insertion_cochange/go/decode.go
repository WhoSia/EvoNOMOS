package main

import (
	"regexp"
	"strings"
	"unicode/utf8"
)

var codingRe = regexp.MustCompile(`^[ \t\f]*#.*?coding[:=][ \t]*([-_.a-zA-Z0-9]+)`)

func firstLine(data []byte, start int) (string, int) {
	for i := start; i < len(data); i++ {
		if data[i] == '\n' {
			return string(data[start:i]), i + 1
		}
	}
	return string(data[start:]), len(data)
}

// detectEncoding mirrors tokenize.detect_encoding on the first two lines.
func detectEncoding(data []byte) string {
	if len(data) >= 3 && data[0] == 0xEF && data[1] == 0xBB && data[2] == 0xBF {
		return "utf-8-sig"
	}
	line1, next := firstLine(data, 0)
	if m := codingRe.FindStringSubmatch(line1); m != nil {
		return strings.ToLower(m[1])
	}
	trimmed := strings.TrimSpace(line1)
	if trimmed == "" || strings.HasPrefix(trimmed, "#") {
		line2, _ := firstLine(data, next)
		if m := codingRe.FindStringSubmatch(line2); m != nil {
			return strings.ToLower(m[1])
		}
	}
	return "utf-8"
}

// decodeSource returns the source text ast.parse(bytes) would compile.
func decodeSource(data []byte) (string, bool) {
	for _, b := range data {
		if b == 0 {
			return "", false
		}
	}
	switch enc := detectEncoding(data); enc {
	case "utf-8", "utf8", "utf_8", "utf-8-sig", "utf8-sig":
		if enc == "utf-8-sig" || enc == "utf8-sig" {
			data = data[3:]
		}
		if !utf8.Valid(data) {
			return "", false
		}
		return string(data), true
	case "ascii", "us-ascii":
		for _, b := range data {
			if b >= 0x80 {
				return "", false
			}
		}
		return string(data), true
	case "iso-8859-1", "iso8859-1", "latin-1", "latin1", "latin_1", "l1", "8859", "cp819":
		var sb strings.Builder
		for _, b := range data {
			sb.WriteRune(rune(b))
		}
		return sb.String(), true
	}
	return "", false
}
