# Test-only hook: invoke the same widgets a user clicks, including Rust worker.
set fixture [file normalize $::env(MP3_GUI_FIXTURE_DIR)]
set address $::env(MP3_GUI_FIXTURE_URL)
set form .viewport.canvas.form
set button $form.actions.download
set field $form.source.links.text
set log $form.log.text
proc fail {message} {
    puts stderr $message
    exit 1
}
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
    puts "click-to-completion-ms=[expr {[clock milliseconds] - $started}]"
    flush stdout
    destroy .
}
proc begin {} {
    global fixture address form field button started
    ::ui::set_mode links
    $field insert 1.0 $address
    $form.folder.entry delete 0 end
    $form.folder.entry insert 0 $fixture
    set started [clock milliseconds]
    $button invoke
    if {[$button cget -state] ne "disabled"} { fail "worker did not start" }
    after 1 check_download
}
after 1 begin
