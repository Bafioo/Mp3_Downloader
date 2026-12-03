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
        fconfigure $fp -encoding utf-8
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
        set deadline [expr {[info exists ::env(MP3_GUI_FIXTURE_TIMEOUT_MS)] ? $::env(MP3_GUI_FIXTURE_TIMEOUT_MS) : 20000}]
        if {[clock milliseconds] - $started > $deadline} { fail "conversion timed out: [$log get 1.0 end]" }
        after 5 check_download
        return
    }
    set report [$log get 1.0 end]
    if {[info exists ::env(MP3_GUI_ARCHIVE_ONLY)]} {
        if {[regexp -all -line {^\[=\] gia scaricato} $report] != 2 ||
            [regexp -line {^\[(ok|x)\]} $report] ||
            [llength [glob -nocomplain -directory $fixture *.mp3]] != 2} {
            fail "persisted archive did not skip both URLs: $report"
        }
        report "persisted archive: both recordings skipped after restarting the app"
        destroy .
        return
    }
    set regression [info exists ::env(MP3_GUI_EXTRA_URL)]
    set expected [expr {$regression ? 2 : 1}]
    if {[regexp -all -line {^\[ok\]} $report] != $expected ||
        [string first {%} $report] < 0 ||
        [llength [glob -nocomplain -directory $fixture *.mp3]] != $expected ||
        ![file exists [file join $fixture downloaded.txt]]} {
        fail "conversion/archive/progress failed: $report"
    }
    if {$regression && ([regexp -all -line {^\[=\] gia scaricato} $report] != 1 ||
        [regexp -all -line {^\[x\]} $report] != 1)} {
        fail "duplicate or invalid URL results did not match: $report"
    }
    report "click-to-completion-ms=[expr {[clock milliseconds] - $started}]"
    destroy .
}
proc begin {} {
    global fixture address form field button started
    if {[info exists ::env(MP3_GUI_FIXTURE_MODE)] && $::env(MP3_GUI_FIXTURE_MODE) eq "songs"} {
        ::ui::set_mode songs
        if {[info exists ::env(MP3_GUI_FIXTURE_QUERY)]} {
            $form.source.songs.text insert 1.0 $::env(MP3_GUI_FIXTURE_QUERY)
        } else {
            $form.source.songs.text insert 1.0 "Artista | Titolo"
        }
    } else {
        ::ui::set_mode links
        if {[info exists ::env(MP3_GUI_ARCHIVE_ONLY)]} {
            $field insert 1.0 "$address\n$::env(MP3_GUI_EXTRA_URL)"
        } elseif {[info exists ::env(MP3_GUI_EXTRA_URL)]} {
            $field insert 1.0 "$::env(MP3_GUI_INVALID_URL)\n$address\n$::env(MP3_GUI_EXTRA_URL)\n$address"
        } else {
            $field insert 1.0 $address
        }
    }
    $form.folder.entry delete 0 end
    $form.folder.entry insert 0 $fixture
    set started [clock milliseconds]
    $button invoke
    if {[$button cget -state] ne "disabled"} { fail "worker did not start" }
    after 1 check_download
}
after 1 begin
