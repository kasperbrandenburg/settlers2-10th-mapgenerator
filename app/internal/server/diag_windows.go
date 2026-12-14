//go:build windows

package server

import (
	"fmt"
	"syscall"
	"unsafe"
)

func regString(key, name string) string {
	var h syscall.Handle
	if syscall.RegOpenKeyEx(syscall.HKEY_LOCAL_MACHINE, syscall.StringToUTF16Ptr(key), 0, syscall.KEY_READ, &h) != nil {
		return ""
	}
	defer syscall.RegCloseKey(h)
	var typ uint32
	var buf [512]uint16
	n := uint32(len(buf) * 2)
	if syscall.RegQueryValueEx(h, syscall.StringToUTF16Ptr(name), nil, &typ, (*byte)(unsafe.Pointer(&buf[0])), &n) != nil {
		return ""
	}
	return syscall.UTF16ToString(buf[:])
}

// osVersion reads the Windows product name and build from the registry (tells Windows Server from a client edition).
func osVersion() string {
	const k = `SOFTWARE\Microsoft\Windows NT\CurrentVersion`
	return fmt.Sprintf("%s, version %s, build %s, edition %s, installation type %s", regString(k, "ProductName"), regString(k, "DisplayVersion"), regString(k, "CurrentBuild"),
		regString(k, "EditionID"), regString(k, "InstallationType"))
}
