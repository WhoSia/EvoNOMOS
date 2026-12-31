package main

import (
	"bufio"
	"fmt"
	"io"
	"os/exec"
	"strconv"
	"strings"
)

// Blobs reads blobs from `git cat-file --batch` with a parse cache, like K1.Blobs.
type Blobs struct {
	cmd   *exec.Cmd
	stdin io.WriteCloser
	out   *bufio.Reader
	cache map[string]*FileInfo
}

func NewBlobs(repo string) (*Blobs, error) {
	cmd := exec.Command("git", "-C", repo, "cat-file", "--batch")
	stdin, err := cmd.StdinPipe()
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
	return &Blobs{cmd: cmd, stdin: stdin, out: bufio.NewReaderSize(stdout, 1<<20), cache: map[string]*FileInfo{}}, nil
}

// Info returns the parsed blob (nil when ast.parse would fail).
func (b *Blobs) Info(sha string) *FileInfo {
	if info, ok := b.cache[sha]; ok {
		return info
	}
	if _, err := io.WriteString(b.stdin, sha+"\n"); err != nil {
		panic(err)
	}
	header, err := b.out.ReadString('\n')
	if err != nil {
		panic(err)
	}
	fields := strings.Fields(header)
	if len(fields) < 3 || fields[1] != "blob" {
		panic("git cat-file: " + strings.TrimSpace(header))
	}
	size, err := strconv.Atoi(fields[2])
	if err != nil {
		panic(err)
	}
	data := make([]byte, size)
	if _, err := io.ReadFull(b.out, data); err != nil {
		panic(err)
	}
	if _, err := b.out.ReadByte(); err != nil {
		panic(err)
	}
	info := Parse(data)
	b.cache[sha] = info
	return info
}

func (b *Blobs) Close() {
	b.stdin.Close()
	if err := b.cmd.Wait(); err != nil {
		fmt.Println("cat-file wait:", err)
	}
}
