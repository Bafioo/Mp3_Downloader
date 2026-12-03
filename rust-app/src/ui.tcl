# Tk 8.6 presentation for the Rust host. All widget operations run on the
# thread that owns Tk; rust_start and rust_poll bridge to the Rust worker.
namespace eval ::ui {
    variable canvas #fdfcfc
    variable soft #f8f7f7
    variable ink #201d1d
    variable body #424245
    variable mute #646262
    variable hairline #e3dede
    variable dark #201d1d
    variable elevated #302c2c
    variable on_dark #fdfcfc
    variable ash #9a9898
    variable danger #ff3b30
    variable mode songs
    variable input_file [file nativename [file normalize songs.txt]]
    variable output_dir [file nativename [file normalize downloads]]
    variable use_archive 1
    variable resize_id ""
    variable form_size {}
    variable stack_output 0
    variable pending_log {}
    variable busy 0
    variable viewport .viewport.canvas
    variable form .viewport.canvas.form
    # Tcl would fold the terminal backslashes into the next input line.
    variable wordmark [join [list \
        " __  __ ____ _____   ____   _____        ___   _ _     ___    _    ____  _____ ____" \
        "|  \\/  |  _ \\___ /  |  _ \\ / _ \\ \\      / / \\ | | |   / _ \\  / \\  |  _ \\| ____|  _ \\" \
        "| |\\/| | |_) ||_ \\  | | | | | | \\ \\ /\\ / /|  \\| | |  | | | |/ _ \\ | | | |  _| | |_) |" \
        "| |  | |  __/___) | | |_| | |_| |\\ V  V / | |\\  | |__| |_| / ___ \\| |_| | |___|  _ <" \
        "|_|  |_|_|  |____/  |____/ \\___/  \\_/\\_/  |_| \\_|_____\\___/_/   \\_\\____/|_____|_| \\_\\" \
    ] "\n"]
}

proc ::ui::label {widget text {color ""} {bold 0}} {
    variable canvas
    variable body
    variable mono
    if {$color eq ""} { set color $body }
    set weight [expr {$bold ? "bold" : "normal"}]
    ::label $widget -text $text -background $canvas -foreground $color \
        -font [list $mono 10 $weight] -anchor w -justify left
    bind $widget <Configure> [list ::ui::wrap_label %W %w]
    return $widget
}

proc ::ui::wrap_label {widget width} {
    set width [expr {max(1, $width - 4)}]
    if {[$widget cget -wraplength] != $width} {
        $widget configure -wraplength $width
        schedule_size
    }
}

proc ::ui::button {widget text primary command} {
    variable canvas
    variable ink
    variable ash
    variable elevated
    variable soft
    variable mono
    set bg [expr {$primary ? $ink : $canvas}]
    set fg [expr {$primary ? $canvas : $ink}]
    set active_bg [expr {$primary ? $elevated : $soft}]
    ::button $widget -text $text -command $command -background $bg \
        -foreground $fg -disabledforeground $ash -activebackground $active_bg \
        -activeforeground $fg -font [list $mono 10] -relief solid -borderwidth 1 \
        -highlightthickness 1 -highlightcolor $ink -highlightbackground $canvas \
        -padx 12 -pady 3 -cursor hand2
    return $widget
}

proc ::ui::entry_style {} {
    variable soft
    variable ink
    variable hairline
    variable mono
    return [list -background $soft -foreground $ink -insertbackground $ink \
        -width 1 -font [list $mono 10] -relief solid -borderwidth 1 \
        -highlightthickness 1 -highlightcolor $ink -highlightbackground $hairline]
}

proc ::ui::build {} {
    variable canvas
    variable viewport
    variable form
    variable mono
    variable ink
    variable mute
    variable wordmark
    variable wordmark_width
    variable hairline
    variable dark
    variable on_dark
    variable body
    variable form_window

    wm title . mp3-downloader
    wm geometry . 760x700
    wm minsize . 360 320
    . configure -background $canvas

    set mono TkFixedFont
    set families [font families]
    foreach candidate {{Berkeley Mono} {JetBrains Mono} Consolas {Courier New}} {
        if {$candidate in $families} {
            set mono $candidate
            break
        }
    }

    frame .viewport -background $canvas
    pack .viewport -fill both -expand 1
    ::canvas $viewport -background $canvas -borderwidth 0 -highlightthickness 0 \
        -yscrollincrement 16 -yscrollcommand [list .viewport.scroll set]
    scrollbar .viewport.scroll -orient vertical -command [list $viewport yview] -takefocus 1
    pack .viewport.scroll -side right -fill y
    pack $viewport -side left -fill both -expand 1
    frame $form -background $canvas -padx 16 -pady 12
    set form_window [$viewport create window 0 0 -window $form -anchor nw]
    bind $viewport <Configure> ::ui::schedule_size
    bind $form <Configure> ::ui::schedule_size
    bind . <MouseWheel> {::ui::scroll_form %W 0 %D}
    if {[tk windowingsystem] eq "x11"} {
        bind . <Button-4> {::ui::scroll_form %W 4 0}
        bind . <Button-5> {::ui::scroll_form %W 5 0}
    }
    bind . <FocusIn> {::ui::reveal_focus %W}

    ::label $form.wordmark -text $wordmark -background $canvas -foreground $ink \
        -font [list $mono 6] -anchor w -justify left
    set wordmark_width [winfo reqwidth $form.wordmark]
    pack $form.wordmark -fill x
    pack [label $form.subtitle {scarica audio mp3 da brani o link youtube. niente fronzoli.} $mute] \
        -fill x -pady {5 0}
    frame $form.rule -background $hairline -height 1
    pack $form.rule -fill x -pady 10

    pack [label $form.source_title {[+] sorgente} $ink 1] -fill x
    frame $form.modes -background $canvas
    pack $form.modes -fill x -pady {6 8}
    pack [button $form.modes.songs {[brani]} 1 {::ui::set_mode songs}] -side left
    pack [button $form.modes.links {[link]} 0 {::ui::set_mode links}] -side left -padx {8 0}

    frame $form.source -background $canvas
    pack $form.source -fill x
    bind $form.source <Configure> ::ui::schedule_size
    foreach {panel hint} {songs {uno per riga. manuale prima del file.} links {un link youtube per riga.}} {
        set panel $form.source.$panel
        frame $panel -background $canvas
        pack [label $panel.hint $hint $mute] -fill x -pady {0 6}
        text $panel.text -height 4 -padx 12 -pady 8 -wrap word {*}[entry_style]
        pack $panel.text -fill x
    }
    frame $form.source.songs.files -background $canvas
    pack $form.source.songs.files -fill x -pady {8 0}
    pack [button $form.source.songs.files.pick {[scegli file]} 0 ::ui::choose_file] -side left
    pack $form.source.songs -fill x

    pack [label $form.output_title {[+] cartella output} $ink 1] -fill x -pady {10 0}
    frame $form.folder -background $canvas
    pack $form.folder -fill x -pady {6 0}
    bind $form.folder <Configure> ::ui::schedule_size
    grid columnconfigure $form.folder 1 -weight 1
    grid [button $form.folder.pick {[scegli cartella]} 0 ::ui::choose_dir] -row 0 -column 0 -sticky w
    bind $form.folder.pick <Configure> ::ui::schedule_size
    entry $form.folder.entry -textvariable ::ui::output_dir {*}[entry_style]
    grid $form.folder.entry -row 0 -column 1 -sticky nsew -padx {8 0}

    frame $form.archive -background $canvas
    pack $form.archive -fill x -pady {10 0}
    checkbutton $form.archive.toggle -text {[x] salta gia scaricati} -variable ::ui::use_archive \
        -background $canvas -foreground $body -activebackground $canvas -activeforeground $ink \
        -selectcolor $canvas -font [list $mono 10] -relief flat -highlightthickness 1 \
        -highlightcolor $ink -highlightbackground $canvas -anchor w
    pack $form.archive.toggle -side left

    frame $form.actions -background $canvas
    pack $form.actions -fill x -pady {10 0}
    pack [button $form.actions.download {[scarica mp3]} 1 ::ui::download] -side left

    pack [label $form.log_title {[x] log} $ink 1] -fill x -pady {10 0}
    frame $form.log -background $dark
    pack $form.log -fill both -expand 1 -pady {6 0}
    scrollbar $form.log.scroll -orient vertical -command [list $form.log.text yview]
    pack $form.log.scroll -side right -fill y
    text $form.log.text -height 7 -width 1 -background $dark -foreground $on_dark \
        -insertbackground $on_dark -font [list $mono 10] -relief flat -borderwidth 0 \
        -highlightthickness 1 -highlightbackground $dark -highlightcolor $on_dark -takefocus 1 \
        -padx 12 -pady 8 -wrap word -state disabled -yscrollcommand [list $form.log.scroll set]
    pack $form.log.text -side left -fill both -expand 1
    foreach {key count kind} {Up -1 units Down 1 units Prior -1 pages Next 1 pages} {
        bind $form.log.text <$key> [join [list [list $form.log.text yview scroll $count $kind] break] "\n"]
    }
    if {[tk windowingsystem] eq "win32"} {
        bind . <Map> {if {"%W" eq "."} {after idle ::ui::apply_caption}}
    }
    after 120 ::ui::apply_icon
    schedule_size
}

proc ::ui::schedule_size {} {
    variable resize_id
    if {$resize_id eq ""} {
        set resize_id [after idle ::ui::sync_size]
    }
}

proc ::ui::sync_size {} {
    variable resize_id ""
    variable viewport
    variable form
    variable wordmark
    variable wordmark_width
    variable mono
    variable stack_output
    variable form_size
    variable form_window

    set width [expr {max(1, [winfo width $viewport])}]
    set compact [expr {$width - 32 < $wordmark_width}]
    set title [expr {$compact ? "mp3-downloader" : $wordmark}]
    if {[$form.wordmark cget -text] ne $title} {
        set type [expr {$compact ? [list $mono 10 bold] : [list $mono 6]}]
        $form.wordmark configure -text $title -font $type
        schedule_size
    }
    set min_entry [expr {max(100, 8 * [winfo reqwidth $form.folder.entry])}]
    set stack [expr {$width - 32 < [winfo reqwidth $form.folder.pick] + 8 + $min_entry}]
    if {$stack != $stack_output} {
        set stack_output $stack
        if {$stack} {
            grid configure $form.folder.pick -columnspan 2
            grid configure $form.folder.entry -row 1 -column 0 -columnspan 2 -padx 0 -pady {4 0}
        } else {
            grid configure $form.folder.pick -columnspan 1
            grid configure $form.folder.entry -row 0 -column 1 -columnspan 1 -padx {8 0} -pady 0
        }
        schedule_size
    }
    set height [expr {max([winfo height $viewport], [winfo reqheight $form])}]
    set size [list $width $height]
    if {$size ne $form_size} {
        set form_size $size
        $viewport itemconfigure $form_window -width $width -height $height
        $viewport configure -scrollregion [list 0 0 $width $height]
    }
}

proc ::ui::scroll_form {widget button delta} {
    variable viewport
    if {[winfo class $widget] eq "Text"} { return }
    lassign [$viewport yview] top bottom
    if {$top == 0.0 && $bottom == 1.0} { return }
    if {$button == 4} {
        set steps -1
    } elseif {$button == 5} {
        set steps 1
    } elseif {$delta != 0} {
        set steps [expr {-max(1, abs($delta) / 120) * ($delta > 0 ? 1 : -1)}]
    } else {
        return
    }
    $viewport yview scroll [expr {$steps * 3}] units
    return -code break
}

proc ::ui::reveal_focus {widget} {
    variable form
    variable viewport
    if {![string match "${form}.*" $widget] || ![winfo ismapped $widget]} { return }
    set top [expr {[winfo rooty $widget] - [winfo rooty $form]}]
    set bottom [expr {$top + [winfo height $widget]}]
    set view_top [$viewport canvasy 0]
    set height [winfo height $viewport]
    set form_height [expr {double(max(1, [winfo height $form]))}]
    if {$top < $view_top} {
        $viewport yview moveto [expr {max(0, $top - 8) / $form_height}]
    } elseif {$bottom > $view_top + $height} {
        $viewport yview moveto [expr {max(0, $bottom - $height + 8) / $form_height}]
    }
}

proc ::ui::set_mode {new_mode} {
    variable form
    variable mode $new_mode
    variable canvas
    variable ink
    set other [expr {$mode eq "links" ? "songs" : "links"}]
    set active $form.source.$mode
    set inactive $form.source.$other
    if {[winfo manager $active] eq ""} {
        set current_focus [focus]
        pack forget $inactive
        pack $active -fill x
        schedule_size
        if {$current_focus in [list $active.text $inactive.text]} {
            focus $active.text
        }
    }
    $form.modes.$mode configure -background $ink -foreground $canvas -relief flat -borderwidth 0
    $form.modes.$other configure -background $canvas -foreground $ink -relief solid -borderwidth 1
}

proc ::ui::choose_file {} {
    variable input_file
    set selected [tk_getOpenFile -title "scegli lista brani" \
        -filetypes {{{Text files} {*.txt}} {{All files} {*.*}}}]
    if {$selected ne ""} {
        set input_file $selected
        tk_messageBox -icon info -type ok -title "file scelto" -message "file canzoni:\n$selected"
    }
}

proc ::ui::choose_dir {} {
    variable output_dir
    set selected [tk_chooseDirectory -title "scegli cartella output"]
    if {$selected ne ""} {
        set output_dir $selected
        tk_messageBox -icon info -type ok -title "cartella scelta" -message "cartella output:\n$selected"
    }
}

proc ::ui::apply_caption {} {
    if {[tk windowingsystem] eq "win32" && [llength [info commands ::rust_caption]]} {
        catch {::rust_caption [wm frame .]}
    }
}

proc ::ui::apply_icon {} {
    if {![info exists ::app_icon] || ![file exists $::app_icon]} { return }
    catch {
        set logo [image create photo -file $::app_icon]
        set factor [expr {max(1, (max([image width $logo], [image height $logo]) + 63) / 64)}]
        if {$factor > 1} {
            set scaled [image create photo]
            $scaled copy $logo -subsample $factor $factor
            image delete $logo
            set logo $scaled
        }
        wm iconphoto . -default $logo
    }
}

proc ::ui::download {} {
    variable busy
    variable form
    variable mode
    variable input_file
    variable output_dir
    variable use_archive
    variable danger
    if {$busy} {
        tk_messageBox -icon info -type ok -title "download in corso" -message "attendi fine download."
        return
    }
    set text [$form.source.$mode.text get 1.0 end]
    if {[catch {rust_start $mode $text $input_file $output_dir $use_archive} issue]} {
        receive_log $danger "\[!\] $issue"
        flush_log
        return
    }
    set busy 1
    $form.actions.download configure -state disabled
    after 1 ::ui::poll
}

# These two commands are dispatched by the Rust host as Tcl_Obj arguments,
# not interpolated into a script, so user filenames/titles are just data.
proc ::receive_log {color message} {
    if {[string length $message] > 1200} {
        set message "[string range $message 0 1198]\u2026"
    }
    lappend ::ui::pending_log $color $message
}

proc ::download_done {} {
    set ::ui::busy 0
    $::ui::form.actions.download configure -state normal
}

proc ::ui::flush_log {} {
    variable form
    variable pending_log
    if {![llength $pending_log]} { return }
    set log $form.log.text
    set follow [expr {[lindex [$log yview] 1] >= 0.999}]
    $log configure -state normal
    try {
        set chunks {}
        set tags [$log tag names]
        foreach {color message} $pending_log {
            set name c_$color
            if {$name ni $tags} {
                $log tag configure $name -foreground $color
                lappend tags $name
            }
            lappend chunks "$message\n" [list $name]
        }
        $log insert end {*}$chunks
        set lines [expr {[lindex [split [$log index end-1c] .] 0] - 1}]
        if {$lines > 400} {
            $log delete 1.0 [expr {$lines - 399}].0
        }
        if {$follow} { $log see end }
    } finally {
        set pending_log {}
        $log configure -state disabled
    }
}

proc ::ui::poll {} {
    variable busy
    variable danger
    if {[catch rust_poll more]} {
        receive_log $danger "\[!\] $more"
        download_done
        set more 0
    }
    flush_log
    if {$busy} {
        after [expr {$more eq "1" ? 16 : 100}] ::ui::poll
    }
}

::ui::build
