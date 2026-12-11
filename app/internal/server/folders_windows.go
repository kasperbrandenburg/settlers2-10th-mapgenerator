//go:build windows

package server

import (
	"os"
	"regexp"
	"syscall"
	"unsafe"
)

var winVar = regexp.MustCompile(`%([^%]+)%`)

// knownDocuments reads the Documents folder the way Explorer does (User Shell Folders, "Personal"): it follows folder redirection and OneDrive.
func knownDocuments() string {
	var h syscall.Handle
	key := syscall.StringToUTF16Ptr(`Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders`)
	if syscall.RegOpenKeyEx(syscall.HKEY_CURRENT_USER, key, 0, syscall.KEY_READ, &h) != nil {
		return ""
	}
	defer syscall.RegCloseKey(h)
	var typ uint32
	var buf [2048]uint16
	n := uint32(len(buf) * 2)
	if syscall.RegQueryValueEx(h, syscall.StringToUTF16Ptr("Personal"), nil, &typ, (*byte)(unsafe.Pointer(&buf[0])), &n) != nil {
		return ""
	}
	s := syscall.UTF16ToString(buf[:])
	return winVar.ReplaceAllStringFunc(s, func(m string) string {
		if v := os.Getenv(m[1 : len(m)-1]); v != "" {
			return v
		}
		return m
	})
}
