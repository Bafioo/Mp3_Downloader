# Test-only hook: invoke the same widgets a user clicks, including Rust worker.
set fixture [file normalize $::env(MP3_GUI_FIXTURE_DIR)]
set address $::env(MP3_GUI_FIXTURE_URL)
set form .viewport.canvas.form
set button $form.actions.download
set field $form.source.links.text
set log $form.log.text
proc report {message} {
    if {[info exists ::env(MP3_GUI_TEST_RESULT)]} {
        set fp [open $::env(MP3_GUI_TEST_RESULT) w]
        puts $fp $message
        close $fp
    } else {
        catch {puts $message; flush stdout}
    }
}
proc fail {message} {
    report $message
    exit 1
}
proc bgerror {message} { fail $::errorInfo }
proc check_download {} {
    global fixture button log started
    if {[$button cget -state] eq "disabled"} {
        if {[clock milliseconds] - $started > 20000} { fail "conversion timed out: [$log get 1.0 end]" }
        after 5 check_download
        return
    }
    set report [$log get 1.0 end]
    if {[string first {[ok]} $report] < 0 ||
        [string first {%} $report] < 0 ||
        [llength [glob -nocomplain -directory $fixture *.mp3]] != 1 ||
        ![file exists [file join $fixture downloaded.txt]]} {
        fail "conversion/archive/progress failed: $report"
    }
    report "click-to-completion-ms=[expr {[clock milliseconds] - $started}]"
    destroy .
}
proc begin {} {
    global fixture address form field button started
    if {[info exists ::env(MP3_GUI_FIXTURE_MODE)] && $::env(MP3_GUI_FIXTURE_MODE) eq "songs"} {
        ::ui::set_mode songs
        $form.source.songs.text insert 1.0 "Artista | Titolo"
    } else {
        ::ui::set_mode links
        $field insert 1.0 $address
    }
    $form.folder.entry delete 0 end
    $form.folder.entry insert 0 $fixture
    set started [clock milliseconds]
    $button invoke
    if {[$button cget -state] ne "disabled"} { fail "worker did not start" }
    after 1 check_download
}
after 1 begin
