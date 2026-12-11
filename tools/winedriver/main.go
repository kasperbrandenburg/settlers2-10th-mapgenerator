// s2winedriver: Win32 helper that runs INSIDE the Wine prefix next to the game's editor (docs/test-automation.md, spike S5).
//
//	s2winedriver list              list top-level windows (hwnd, class, title, pid) and dump each window's menu with command ids
//	s2winedriver cmd HWND ID       PostMessage(HWND, WM_COMMAND, ID, 0)   (use ids from `list`)
//	s2winedriver text HWND STRING  send characters (WM_CHAR) to a window
//	s2winedriver close HWND        PostMessage(WM_CLOSE)
//	s2winedriver steps STEP...|@FILE scripted: waitmain:SECS cmd:ID wait:TITLE:SECS click:TEXT settext:WIN:TEXT read:TITLE lv:TITLE:COLS check:TEXT:0|1 idok:TITLE echo:TEXT lb:TITLE lbsel:TITLE:TEXT tv:TITLE tvsel:TITLE:TEXT lvsel:TITLE:TEXT combo:TITLE:TEXT dump closewin:TITLE sleep:N ('+' = space)
//
// Standard library only (syscall + user32), build: GOOS=windows GOARCH=386 go build -o s2winedriver.exe . ; output on stdout.
package main

import (
	"fmt"
	"os"
	"strconv"
	"strings"
	"syscall"
	"time"
	"unsafe"
)

var (
	user32            = syscall.NewLazyDLL("user32.dll")
	pEnumWindows      = user32.NewProc("EnumWindows")
	pGetWindowTextW   = user32.NewProc("GetWindowTextW")
	pGetClassNameW    = user32.NewProc("GetClassNameW")
	pGetWindowThread  = user32.NewProc("GetWindowThreadProcessId")
	pIsWindowVisible  = user32.NewProc("IsWindowVisible")
	pGetMenu          = user32.NewProc("GetMenu")
	pGetMenuItemCount = user32.NewProc("GetMenuItemCount")
	pGetMenuStringW   = user32.NewProc("GetMenuStringW")
	pGetMenuItemID    = user32.NewProc("GetMenuItemID")
	pGetSubMenu       = user32.NewProc("GetSubMenu")
	pPostMessageW     = user32.NewProc("PostMessageW")
	pEnumChildWindows = user32.NewProc("EnumChildWindows")
	pSendMessageW     = user32.NewProc("SendMessageW")
	pSendMessageTW    = user32.NewProc("SendMessageTimeoutW")
	kernel32          = syscall.NewLazyDLL("kernel32.dll")
	pOpenProcess      = kernel32.NewProc("OpenProcess")
	pVirtualAllocEx   = kernel32.NewProc("VirtualAllocEx")
	pWriteProcMem     = kernel32.NewProc("WriteProcessMemory")
	pReadProcMem      = kernel32.NewProc("ReadProcessMemory")
	pCloseHandle      = kernel32.NewProc("CloseHandle")
)

const (
	wmCommand = 0x0111
	wmChar    = 0x0102
	wmClose   = 0x0010
	wmSetText = 0x000C
	bmClick   = 0x00F5
)

type win struct {
	h            uintptr
	class, title string
	visible      bool
}

func topWindows() []win {
	var out []win
	cb := syscall.NewCallback(func(h uintptr, _ uintptr) uintptr {
		vis, _, _ := pIsWindowVisible.Call(h)
		out = append(out, win{h, class(h), text(h), vis != 0})
		return 1
	})
	pEnumWindows.Call(cb, 0)
	return out
}

func children(h uintptr) []win {
	var out []win
	cb := syscall.NewCallback(func(c uintptr, _ uintptr) uintptr {
		vis, _, _ := pIsWindowVisible.Call(c)
		out = append(out, win{c, class(c), text(c), vis != 0})
		return 1
	})
	pEnumChildWindows.Call(h, cb, 0)
	return out
}

func findTop(sub string, needVisible bool) (win, bool) {
	for _, w := range topWindows() {
		if (w.visible || !needVisible) && strings.Contains(w.title, sub) && w.title != "" {
			return w, true
		}
	}
	return win{}, false
}

func mainEditor() (win, bool) {
	for _, w := range topWindows() {
		if w.visible && strings.HasPrefix(w.class, "Afx:") && strings.Contains(w.title, "Editor") {
			return w, true
		}
	}
	return win{}, false
}

func dumpVisible() {
	for _, w := range topWindows() {
		if !w.visible {
			continue
		}
		fmt.Printf("  window 0x%x class=%q title=%q\n", w.h, w.class, w.title)
		for _, c := range children(w.h) {
			fmt.Printf("      child 0x%x class=%q text=%q visible=%v\n", c.h, c.class, c.title, c.visible)
		}
	}
}

// getText reads a control's text with WM_GETTEXT (GetWindowText does not work across processes).
func getText(h uintptr) string {
	b := make([]uint16, 512)
	var res uintptr
	pSendMessageTW.Call(h, 0x000D, 512, uintptr(unsafe.Pointer(&b[0])), 0x2, 2000, uintptr(unsafe.Pointer(&res)))
	return syscall.UTF16ToString(b)
}

// listView dumps a SysListView32 of another process: LVM_GETITEMCOUNT, then LVM_GETITEMTEXTW per item/column through remote memory.
func listView(h uintptr, cols int) []string {
	var pid uint32
	pGetWindowThread.Call(h, uintptr(unsafe.Pointer(&pid)))
	proc, _, _ := pOpenProcess.Call(0x1F0FFF, 0, uintptr(pid))
	if proc == 0 {
		return []string{"OpenProcess failed"}
	}
	defer pCloseHandle.Call(proc)
	remote, _, _ := pVirtualAllocEx.Call(proc, 0, 4096, 0x3000, 0x04)
	if remote == 0 {
		return []string{"VirtualAllocEx failed"}
	}
	n, _, _ := pSendMessageW.Call(h, 0x1004, 0, 0) // LVM_GETITEMCOUNT
	var out []string
	for i := 0; i < int(n) && i < 500; i++ {
		row := ""
		for c := 0; c < cols; c++ {
			// LVITEMW (32-bit): mask,iItem,iSubItem,state,stateMask,pszText,cchTextMax,...
			var item [13]uint32
			item[0] = 0x1 // LVIF_TEXT
			item[1] = uint32(i)
			item[2] = uint32(c)
			item[5] = uint32(remote + 256)
			item[6] = 200
			var wr uintptr
			pWriteProcMem.Call(proc, remote, uintptr(unsafe.Pointer(&item[0])), 52, uintptr(unsafe.Pointer(&wr)))
			pSendMessageW.Call(h, 0x1073, uintptr(i), remote) // LVM_GETITEMTEXTW
			buf := make([]uint16, 200)
			var rd uintptr
			pReadProcMem.Call(proc, remote+256, uintptr(unsafe.Pointer(&buf[0])), 400, uintptr(unsafe.Pointer(&rd)))
			if c > 0 {
				row += " | "
			}
			row += syscall.UTF16ToString(buf)
		}
		out = append(out, row)
	}
	return append([]string{fmt.Sprintf("%d items", n)}, out...)
}

// remoteProc opens the process that owns window h and allocates a scratch buffer in it (TreeView/ListView messages carry pointers).
func remoteProc(h uintptr) (uintptr, uintptr) {
	var pid uint32
	pGetWindowThread.Call(h, uintptr(unsafe.Pointer(&pid)))
	proc, _, _ := pOpenProcess.Call(0x1F0FFF, 0, uintptr(pid))
	if proc == 0 {
		return 0, 0
	}
	remote, _, _ := pVirtualAllocEx.Call(proc, 0, 4096, 0x3000, 0x04)
	return proc, remote
}

// treeText reads the text of a tree item (TVM_GETITEMW; TVITEMW 32-bit = 10 dwords).
func treeText(h, proc, remote, item uintptr) string {
	var it [10]uint32
	it[0] = 0x1 // TVIF_TEXT
	it[1] = uint32(item)
	it[4] = uint32(remote + 256)
	it[5] = 200
	var wr uintptr
	pWriteProcMem.Call(proc, remote, uintptr(unsafe.Pointer(&it[0])), 40, uintptr(unsafe.Pointer(&wr)))
	pSendMessageW.Call(h, 0x113E, 0, remote) // TVM_GETITEMW
	buf := make([]uint16, 200)
	var rd uintptr
	pReadProcMem.Call(proc, remote+256, uintptr(unsafe.Pointer(&buf[0])), 400, uintptr(unsafe.Pointer(&rd)))
	return syscall.UTF16ToString(buf)
}

// walkTree expands and visits every item depth-first; visit returns true to stop.
func walkTree(h, proc, remote, first uintptr, depth int, path string, visit func(item uintptr, path string) bool) bool {
	for it := first; it != 0; {
		name := treeText(h, proc, remote, it)
		full := path + "/" + name
		if visit(it, full) {
			return true
		}
		pSendMessageW.Call(h, 0x1102, 2, it) // TVM_EXPAND, TVE_EXPAND
		if child, _, _ := pSendMessageW.Call(h, 0x110A, 4, it); child != 0 && depth < 6 {
			if walkTree(h, proc, remote, child, depth+1, full, visit) {
				return true
			}
		}
		it, _, _ = pSendMessageW.Call(h, 0x110A, 1, it) // TVM_GETNEXTITEM, TVGN_NEXT
	}
	return false
}

func firstOfClass(title, class string) (uintptr, bool) {
	w, f := findTop(title, true)
	if !f {
		return 0, false
	}
	for _, c := range children(w.h) {
		if c.class == class {
			return c.h, true
		}
	}
	return 0, false
}

func clean(s string) string { return strings.ReplaceAll(strings.ReplaceAll(s, "&", ""), ".", "") }

// runSteps executes a scripted sequence, e.g.  open:60 cmd:32860 wait:Statistics:20 click:Save+to+File ...
func runSteps(steps []string) {
	t0 := time.Now()
	logf := func(f string, a ...interface{}) {
		fmt.Printf("[%5.1fs] "+f+"\n", append([]interface{}{time.Since(t0).Seconds()}, a...)...)
	}
	for _, st := range steps {
		p := strings.SplitN(st, ":", 3)
		arg := func(i int) string {
			if i < len(p) {
				return strings.ReplaceAll(p[i], "+", " ")
			}
			return ""
		}
		switch p[0] {
		case "sleep":
			n, _ := strconv.Atoi(arg(1))
			time.Sleep(time.Duration(n) * time.Second)
			logf("sleep %d", n)
		case "waitmain": // waitmain:SECS  main editor window visible and its title contains a map name
			n, _ := strconv.Atoi(arg(1))
			ok := false
			for i := 0; i < n*2; i++ {
				if w, f := mainEditor(); f && strings.Contains(w.title, ".s2m") {
					logf("main window: %q", w.title)
					ok = true
					break
				}
				time.Sleep(500 * time.Millisecond)
			}
			if !ok {
				logf("TIMEOUT waiting for the editor window with a map")
				dumpVisible()
				return
			}
		case "cmd":
			id, _ := strconv.Atoi(arg(1))
			w, f := mainEditor()
			if !f {
				logf("no editor window")
				return
			}
			pPostMessageW.Call(w.h, wmCommand, uintptr(id), 0)
			logf("WM_COMMAND %d -> 0x%x", id, w.h)
		case "wait": // wait:TITLE:SECS
			n, _ := strconv.Atoi(arg(2))
			ok := false
			for i := 0; i < n*2; i++ {
				if w, f := findTop(arg(1), true); f {
					logf("found window %q 0x%x", w.title, w.h)
					ok = true
					break
				}
				time.Sleep(500 * time.Millisecond)
			}
			if !ok {
				logf("TIMEOUT waiting for window %q", arg(1))
				dumpVisible()
				return
			}
		case "click": // click:BUTTON TEXT  (any visible window)
			done := false
			for _, w := range topWindows() {
				if !w.visible {
					continue
				}
				for _, c := range children(w.h) {
					if c.class == "Button" && c.visible && clean(c.title) == clean(arg(1)) {
						pPostMessageW.Call(c.h, bmClick, 0, 0)
						logf("clicked %q in %q", c.title, w.title)
						done = true
						break
					}
				}
				if done {
					break
				}
			}
			if !done {
				logf("button %q not found", arg(1))
				dumpVisible()
				return
			}
		case "settext": // settext:WINDOW TITLE:TEXT  (first visible Edit child, or ComboBox edit)
			w, f := findTop(arg(1), true)
			if !f {
				logf("window %q not found", arg(1))
				dumpVisible()
				return
			}
			for _, c := range children(w.h) {
				if c.class == "Edit" && c.visible {
					u, _ := syscall.UTF16PtrFromString(arg(2))
					pSendMessageW.Call(c.h, wmSetText, 0, uintptr(unsafe.Pointer(u)))
					logf("set text of 0x%x in %q", c.h, w.title)
					break
				}
			}
		case "read": // read:TITLE  prints "label = value" for every Edit (label = preceding Static)
			w, f := findTop(arg(1), true)
			if !f {
				logf("window %q not found", arg(1))
				return
			}
			label := ""
			for _, c := range children(w.h) {
				if c.class == "Static" && c.title != "" {
					label = c.title
				}
				if c.class == "Edit" {
					fmt.Printf("VALUE %s = %s\n", label, getText(c.h))
				}
			}
		case "lv": // lv:TITLE:COLS  dump every list view of the window
			w, f := findTop(arg(1), true)
			if !f {
				logf("window %q not found", arg(1))
				return
			}
			cols, _ := strconv.Atoi(arg(2))
			if cols == 0 {
				cols = 2
			}
			for _, c := range children(w.h) {
				if c.class == "SysListView32" {
					fmt.Printf("LISTVIEW 0x%x\n", c.h)
					for _, l := range listView(c.h, cols) {
						fmt.Printf("  ROW %s\n", l)
					}
				}
			}
		case "check": // check:BUTTON TEXT:0|1  set a check box (BM_SETCHECK) and report it
			for _, w := range topWindows() {
				if !w.visible {
					continue
				}
				for _, c := range children(w.h) {
					if c.class == "Button" && c.visible && clean(c.title) == clean(arg(1)) {
						v, _ := strconv.Atoi(arg(2))
						pSendMessageW.Call(c.h, 0x00F1, uintptr(v), 0)    // BM_SETCHECK
						st, _, _ := pSendMessageW.Call(c.h, 0x00F0, 0, 0) // BM_GETCHECK
						logf("checkbox %q now %d", c.title, st)
					}
				}
			}
		case "idok": // idok:TITLE  send IDOK (WM_COMMAND 1) to the dialog
			if w, f := findTop(arg(1), true); f {
				pPostMessageW.Call(w.h, 0x0111, 1, 0)
				logf("IDOK -> %q", w.title)
			} else {
				logf("window %q not found", arg(1))
			}
		case "echo":
			fmt.Printf("ECHO %s\n", arg(1))
		case "lb", "lbsel": // lb:TITLE dump the list box; lbsel:TITLE:TEXT select the entry with that text (LB_SETCURSEL + LBN_SELCHANGE)
			h, f := firstOfClass(arg(1), "ListBox")
			if !f {
				logf("list box in %q not found", arg(1))
				dumpVisible()
				return
			}
			n, _, _ := pSendMessageW.Call(h, 0x018B, 0, 0) // LB_GETCOUNT
			logf("list box 0x%x with %d entries", h, int32(n))
			for i := 0; i < int(n); i++ {
				buf := make([]uint16, 200)
				pSendMessageW.Call(h, 0x0189, uintptr(i), uintptr(unsafe.Pointer(&buf[0]))) // LB_GETTEXT (Wine marshals it)
				t := syscall.UTF16ToString(buf)
				if p[0] == "lb" {
					fmt.Printf("  ITEM %d %s\n", i, t)
				} else if t == arg(2) || strings.HasPrefix(t, arg(2)) {
					pSendMessageW.Call(h, 0x0186, uintptr(i), 0) // LB_SETCURSEL
					logf("lbsel %q -> %d", t, i)
					break
				}
			}
		case "tv": // tv:TITLE  dump every tree item (expanding all)
			h, f := firstOfClass(arg(1), "SysTreeView32")
			if !f {
				logf("tree view in %q not found", arg(1))
				dumpVisible()
				return
			}
			proc, remote := remoteProc(h)
			root, _, _ := pSendMessageW.Call(h, 0x110A, 0, 0)
			walkTree(h, proc, remote, root, 0, "", func(it uintptr, path string) bool { fmt.Printf("  NODE %s\n", path); return false })
		case "tvsel": // tvsel:TITLE:TEXT  select the first tree item whose text equals TEXT
			h, f := firstOfClass(arg(1), "SysTreeView32")
			if !f {
				logf("tree view in %q not found", arg(1))
				return
			}
			proc, remote := remoteProc(h)
			root, _, _ := pSendMessageW.Call(h, 0x110A, 0, 0)
			want := arg(2)
			ok := walkTree(h, proc, remote, root, 0, "", func(it uintptr, path string) bool {
				if path == want || strings.HasSuffix(path, "/"+want) {
					pSendMessageW.Call(h, 0x110B, 9, it) // TVM_SELECTITEM, TVGN_CARET
					return true
				}
				return false
			})
			logf("tvsel %q -> %v", want, ok)
		case "lvsel": // lvsel:TITLE:TEXT  select the first list view row whose first column equals TEXT
			h, f := firstOfClass(arg(1), "SysListView32")
			if !f {
				logf("list view in %q not found", arg(1))
				return
			}
			rows := listView(h, 1)
			hit := -1
			for i, r := range rows[1:] {
				if r == arg(2) {
					hit = i
					break
				}
			}
			if hit >= 0 {
				proc, remote := remoteProc(h)
				var item [13]uint32
				item[3], item[4] = 0x3, 0x3 // LVIS_SELECTED|LVIS_FOCUSED
				var wr uintptr
				pWriteProcMem.Call(proc, remote, uintptr(unsafe.Pointer(&item[0])), 52, uintptr(unsafe.Pointer(&wr)))
				pSendMessageW.Call(h, 0x102B, uintptr(hit), remote) // LVM_SETITEMSTATE
			}
			logf("lvsel %q -> row %d", arg(2), hit)
		case "combo": // combo:TITLE:TEXT  select the combo box entry with that text (CB_SELECTSTRING + notification)
			h, f := firstOfClass(arg(1), "ComboBox")
			if !f {
				logf("combo box in %q not found", arg(1))
				return
			}
			u, _ := syscall.UTF16PtrFromString(arg(2))
			r, _, _ := pSendMessageW.Call(h, 0x014D, ^uintptr(0), uintptr(unsafe.Pointer(u))) // CB_SELECTSTRING
			logf("combo %q -> %d", arg(2), int32(r))
		case "dump":
			logf("dump")
			dumpVisible()
		case "closewin": // closewin:TITLE
			if w, f := findTop(arg(1), true); f {
				pPostMessageW.Call(w.h, wmClose, 0, 0)
				logf("closed %q", w.title)
			}
		}
	}
	logf("steps finished")
}

func text(h uintptr) string {
	b := make([]uint16, 256)
	pGetWindowTextW.Call(h, uintptr(unsafe.Pointer(&b[0])), 256)
	return syscall.UTF16ToString(b)
}

func class(h uintptr) string {
	b := make([]uint16, 128)
	pGetClassNameW.Call(h, uintptr(unsafe.Pointer(&b[0])), 128)
	return syscall.UTF16ToString(b)
}

func dumpMenu(m uintptr, indent string) {
	n, _, _ := pGetMenuItemCount.Call(m)
	if int32(n) < 0 {
		return
	}
	for i := 0; i < int(n); i++ {
		b := make([]uint16, 128)
		pGetMenuStringW.Call(m, uintptr(i), uintptr(unsafe.Pointer(&b[0])), 128, 0x400) // MF_BYPOSITION
		id, _, _ := pGetMenuItemID.Call(m, uintptr(i))
		sub, _, _ := pGetSubMenu.Call(m, uintptr(i))
		label := syscall.UTF16ToString(b)
		if sub != 0 {
			fmt.Printf("%s[%d] %q  (submenu)\n", indent, i, label)
			dumpMenu(sub, indent+"    ")
		} else if int32(id) == 0 {
			fmt.Printf("%s[%d] ---- separator\n", indent, i)
		} else {
			fmt.Printf("%s[%d] %q  id=%d\n", indent, i, label, id)
		}
	}
}

func list() {
	cb := syscall.NewCallback(func(h uintptr, _ uintptr) uintptr {
		var pid uint32
		pGetWindowThread.Call(h, uintptr(unsafe.Pointer(&pid)))
		vis, _, _ := pIsWindowVisible.Call(h)
		menu, _, _ := pGetMenu.Call(h)
		fmt.Printf("hwnd=0x%x pid=%d visible=%d class=%q title=%q menu=%v\n", h, pid, vis, class(h), text(h), menu != 0)
		if menu != 0 {
			dumpMenu(menu, "    ")
		}
		// child windows (dialogs, buttons, edits) one level deep
		cb2 := syscall.NewCallback(func(c uintptr, _ uintptr) uintptr {
			fmt.Printf("    child hwnd=0x%x class=%q text=%q\n", c, class(c), text(c))
			return 1
		})
		pEnumChildWindows.Call(h, cb2, 0)
		return 1
	})
	pEnumWindows.Call(cb, 0)
}

func hwnd(s string) uintptr {
	v, err := strconv.ParseUint(s, 0, 32)
	if err != nil {
		fmt.Println("bad hwnd:", s)
		os.Exit(2)
	}
	return uintptr(v)
}

func main() {
	if len(os.Args) < 2 {
		fmt.Println("usage: s2winedriver list | cmd HWND ID | text HWND STRING | close HWND")
		os.Exit(2)
	}
	switch os.Args[1] {
	case "list":
		list()
	case "steps":
		steps := os.Args[2:]
		if len(steps) == 1 && strings.HasPrefix(steps[0], "@") { // steps in a text file, one per line (long command lines break Wine's explorer)
			b, err := os.ReadFile(steps[0][1:])
			if err != nil {
				fmt.Println("cannot read steps file:", err)
				os.Exit(2)
			}
			steps = nil
			for _, l := range strings.Split(strings.ReplaceAll(string(b), "\r", ""), "\n") {
				if strings.TrimSpace(l) != "" {
					steps = append(steps, l)
				}
			}
		}
		runSteps(steps)
	case "cmd":
		id, _ := strconv.Atoi(os.Args[3])
		r, _, _ := pPostMessageW.Call(hwnd(os.Args[2]), wmCommand, uintptr(id), 0)
		fmt.Println("posted WM_COMMAND", id, "ok =", r)
	case "text":
		for _, c := range os.Args[3] {
			pPostMessageW.Call(hwnd(os.Args[2]), wmChar, uintptr(c), 0)
		}
	case "close":
		pPostMessageW.Call(hwnd(os.Args[2]), wmClose, 0, 0)
	}
}
