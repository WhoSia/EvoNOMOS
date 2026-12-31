package main

import (
	"bufio"
	"io"
	"os/exec"
	"strconv"
	"strings"
)

// Blobs parses git blobs on demand through one `git cat-file --batch` process.
type Blobs struct {
	cmd   *exec.Cmd
	in    io.WriteCloser
	out   *bufio.Reader
	cache map[string]*FileInfo
}

func NewBlobs(repo string) (*Blobs, error) {
	cmd := exec.Command("git", "-C", repo, "cat-file", "--batch")
	in, err := cmd.StdinPipe()
	if err != nil {
		return nil, err
	}
	stdout, err := cmd.StdoutPipe()
	if err != nil {
		return nil, err
	}
	if err := cmd.Start(); err != nil {
		return nil, err
	}
	return &Blobs{cmd: cmd, in: in, out: bufio.NewReader(stdout), cache: map[string]*FileInfo{}}, nil
}

func (b *Blobs) Close() {
	b.in.Close()
	_ = b.cmd.Wait()
}

// Info returns the parsed shape of Go blob sha (nil when missing or unparseable).
func (b *Blobs) Info(sha string) *FileInfo {
	if fi, ok := b.cache[sha]; ok {
		return fi
	}
	if _, err := io.WriteString(b.in, sha+"\n"); err != nil {
		return nil
	}
	header, err := b.out.ReadString('\n')
	if err != nil {
		return nil
	}
	f := strings.Fields(header)
	if len(f) < 3 || f[1] != "blob" {
		b.cache[sha] = nil
		return nil
	}
	size, err := strconv.Atoi(f[2])
	if err != nil {
		return nil
	}
	data := make([]byte, size)
	if _, err := io.ReadFull(b.out, data); err != nil {
		return nil
	}
	if _, err := b.out.Discard(1); err != nil {
		return nil
	}
	fi := ParseGo(data)
	b.cache[sha] = fi
	return fi
}
