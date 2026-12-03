# Display-backed UI smoke with the Rust boundary replaced by a deterministic
# stub. Run from the repository root with a Tcl 8.6 interpreter and Tk,
# or set MP3_GUI_TEST_SCRIPT to this script's absolute path and launch the
# Rust executable built with --features gui-test-hook.
proc ui_test_report {message} {
    if {[info exists ::env(MP3_GUI_TEST_RESULT)]} {
        set fp [open $::env(MP3_GUI_TEST_RESULT) w]
        puts $fp $message
        close $fp
    } else {
        catch {puts $message}
    }
}
if {[catch {
    package require Tk
    wm withdraw .
    if {![namespace exists ::ui]} {
        set app_icon Images/icon.png
        source rust-app/src/ui.tcl
    }

    proc check {condition description} {
        if {![uplevel 1 [list expr $condition]]} { error $description }
    }
    proc bgerror {message} { ui_test_report $::errorInfo; exit 1 }
    proc rust_start {mode manual file output archive} {
        if {[string trim $manual] eq ""} { error "niente brani." }
        set ::received [list $mode $manual $file $output $archive]
    }
    proc rust_poll {} {
        receive_log #fdfcfc {[+] prova}
        receive_log #30d158 {[ok] test}
        download_done
        return 0
    }

    wm deiconify .
    update
    set form $::ui::form
    set viewport $::ui::viewport
    check {[wm title .] eq "mp3-downloader"} "window title"
    check {[wm minsize .] eq {360 320}} "window minimum"
    check {[$form.wordmark cget -text] eq $::ui::wordmark} "wide wordmark"
    check {[winfo ismapped $form.source.songs.text]} "initial songs mode"
    check {![winfo ismapped $form.source.links.text]} "links initially hidden"

    $form.source.songs.text insert end "Artista | Titolo"
    $form.modes.links invoke
    update
    check {[winfo ismapped $form.source.links.text]} "links mode"
    check {![winfo ismapped $form.source.songs.text]} "songs hidden"
    check {[$form.modes.links cget -background] eq "#201d1d"} "active link style"
    $form.source.links.text insert end "https://youtu.be/example"
    $form.modes.songs invoke
    update
    check {[$form.source.songs.text get 1.0 end-1c] eq "Artista | Titolo"} "song input preserved"
    $form.modes.links invoke
    update
    check {[$form.source.links.text get 1.0 end-1c] eq "https://youtu.be/example"} "link input preserved"

    wm geometry . 360x320
    update
    check {[winfo width $form] == [winfo width $viewport]} "form width tracks viewport"
    check {[lindex [$viewport yview] 1] < 1.0} "short viewport scrolls"
    # On a low-DPI desktop the 6pt mark can still fit at the minimum width.
    # Increase the cached requirement to exercise the high-DPI fallback.
    set ::ui::wordmark_width [expr {[winfo width $viewport] + 1}]
    ::ui::sync_size
    update
    check {[$form.wordmark cget -text] eq "mp3-downloader"} "compact wordmark"

    $form.archive.toggle invoke
    $form.actions.download invoke
    check {[$form.actions.download cget -state] eq "disabled"} "active download disables start"
    check {[lindex $received 0] eq "links"} "selected mode sent to worker"
    check {[string trim [lindex $received 1]] eq "https://youtu.be/example"} "links sent intact"
    check {[lindex $received 4] == 0} "archive toggle sent to worker"
    after 25 {set ::tick 1}
    vwait ::tick
    check {[$form.actions.download cget -state] eq "normal"} "completion reenables start"
    set log $form.log.text
    check {[string first {[ok] test} [$log get 1.0 end-1c]] >= 0} "completion displayed"
    for {set i 0} {$i < 500} {incr i} { receive_log #fdfcfc "line $i" }
    ::ui::flush_log
    check {[$log get 1.0 1.end] eq "line 100"} "log keeps latest 400 lines"
    check {[$log get 400.0 400.end] eq "line 499"} "latest activity retained"
    check {[$log cget -state] eq "disabled"} "log remains read-only"

    $form.source.links.text delete 1.0 end
    $form.actions.download invoke
    check {[$form.actions.download cget -state] eq "normal"} "invalid input doesn't disable start"
    check {[string match "*niente brani.*" [$log get 400.0 400.end]]} "invalid input visible"

    ui_test_report "Tk UI smoke passed"
    destroy .
} message]} {
    ui_test_report $::errorInfo
    exit 1
}
