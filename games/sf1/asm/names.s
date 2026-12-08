; Super Famista 1 English names: draw each player name from a pre-rendered 40 px strip (5 tiles, 1bpp) into a
; pool of BG3 font tiles ($61-$C4, the kana the English build no longer needs). Placed at $21:8000 (file 0x108000).
; Name strips: bank $20, $8000 + id*40 (8 rows x 5 tiles, low bitplane only; high bitplane stays 0 in VRAM).
; Record name bytes in the English ROM: byte0 = id low, byte1 = $80 | id high, bytes 2-9 = 0.
.p816
.smart +

POOL_FIRST = $61
SLOTS      = 20
GFX_BANK   = $20
LABELS     = 504              ; strip after the 504 names: in-game panel label tiles (build_sf1.py)
; work area $7E:7F00-$7FFF (unused by the game: docs/re/sf1.md). Low words, used with DB = $7E.
LOCK       = $7F00            ; 1 while the main loop edits the queue
COUNT      = $7F01            ; queued uploads
CHRBASE    = $7F02            ; BG3 chr base (VRAM word) for the current draw
TID        = $7F04            ; scratch: name id
TTILE      = $7F06            ; scratch: first pool tile
TSLOT      = $7F08            ; scratch
TBOT       = $7F0A            ; scratch: bottom-row buffer address
TSCR       = $7F0C            ; scratch: list base address
TATTR      = $7F0E            ; list attribute byte for the current list draw
QUEUE      = $7F10            ; 24 x (vram word addr, src addr, frame stamp) = 6 bytes each, to $7F9F
QMAX       = 24
QSTALE     = 4                ; drop entries queued more than this many frames ago (screen may have changed)
KEYS       = $7FA0            ; 20 x 16-bit: bottom-row buffer address that owns the slot
AGES       = $7FC8            ; 20 x 16-bit: last use
CLOCK      = $7FF0
TRET       = $7FF2            ; NMI tail: saved return address (3 bytes)
FRAME      = $010C            ; the game's NMI counter (8-bit, bank 0)
L7E        = $7E0000          ; add to a low word for a long address (NMI runs with DB = 0)

.segment "CODE"
        jml     nmi_hook        ; $21:8000
        jml     site_lineup     ; $21:8004
        jml     site_panel      ; $21:8008
        jml     site_order      ; $21:800C
        jml     site_bench      ; $21:8010

; ---- NMI tail ($00:85C5, replaces REP #$20 / PLY / PLX): upload up to 6 queued strips after the game's own
; DMAs (main code pre-sets $2116 for those, and $2116 can't be read back, so going first would misdirect them).
; Runs on lag frames too (the $0100 path skips to $85C5 with the interrupted DB), so DB is set here.
.a8
.i16
nmi_hook:
        phb
        pea     $0000
        plb
        plb
        php
        rep     #$30
        pha
        phx
        sep     #$20
        lda     f:L7E+LOCK
        ora     $0108           ; lag frame with a general DMA still pending (its $2116 is preset): wait
        beq     @go
        brl     @out
@go:    lda     f:L7E+COUNT
        bne     @go2
        brl     @out
@go2:
        rep     #$20            ; main code pre-loads channel 0 and NMI fires it later: save $4300-$4307, restore after
        lda     $4306
        pha
        lda     $4300
        pha
        lda     $4302
        pha
        lda     $4304
        pha
        sep     #$20
        ldx     #12             ; per-NMI budget: 12 x 40 bytes
@next:  lda     f:L7E+COUNT
        beq     @done
        dec     a
        sta     f:L7E+COUNT
        phx
        rep     #$20
        and     #$00FF
        asl     a
        sta     f:L7E+TSCR
        asl     a
        adc     f:L7E+TSCR      ; index * 6
        tax
        sep     #$20
        lda     a:FRAME
        sec
        sbc     f:L7E+QUEUE+4,x
        cmp     #QSTALE+1
        bcc     @fresh
        plx                     ; stale: drop it, budget unchanged
        bra     @next
@fresh: rep     #$20
        lda     f:L7E+QUEUE,x
        sta     $2116
        lda     f:L7E+QUEUE+2,x
        sta     $4302
        lda     #40
        sta     $4305
        sep     #$20
        stz     $2115           ; increment after the low byte: writes bitplane 0 only
        lda     #GFX_BANK
        sta     $4304
        stz     $4300
        lda     #$18
        sta     $4301
        lda     #$01
        sta     $420B
        lda     #$80
        sta     $2115
        plx
        dex
        bne     @next
@done:  rep     #$20
        pla
        sta     $4304
        pla
        sta     $4302
        pla
        sta     $4300
        pla
        sta     $4306
@out:   rep     #$30
        plx
        pla
        plp
        plb
        ; displaced REP #$20 / PLY / PLX: those pull the NMI frame, so lift our return address out of the way
        rep     #$30
        sta     f:L7E+TSCR      ; A is restored by the PLA at $85C9 anyway
        pla                     ; return address low/high
        sta     f:L7E+TRET
        sep     #$20
        pla                     ; return bank
        sta     f:L7E+TRET+2
        rep     #$30
        ply
        plx
        sep     #$20
        lda     f:L7E+TRET+2
        pha
        rep     #$20
        lda     f:L7E+TRET
        pha
        rtl                     ; M = 16 on return, as REP #$20 left it

; ---- draw_name: X = record pointer (bank $7E), Y = bottom-row buffer address (bank $7E), CHRBASE set ------
; Writes 5 pool tile numbers on the bottom row and blank ($60) on the row above (the old dakuten row), queues
; the strip upload. Leaves attribute bytes alone. Preserves X/Y/DB. Call with M = 8, X = 16.
.a8
.i16
draw_name:
        phb
        php
        rep     #$30
        phx
        phy
        pea     $7E7E
        plb
        plb
        sty     a:TBOT
        lda     a:$0000,x
        bmi     @eng
        lda     #0              ; not an English record: draw id 0 rather than garbage
@eng:   and     #$01FF
        sta     a:TID
        ; the slot this buffer address owns, else the least recently used one
        ldx     #0
@find:  lda     a:KEYS,x
        cmp     a:TBOT
        beq     @have
        inx
        inx
        cpx     #SLOTS*2
        bne     @find
        ldx     #0
        ldy     #2
@lru:   lda     a:AGES,y
        cmp     a:AGES,x
        bcs     @older
        tyx
@older: iny
        iny
        cpy     #SLOTS*2
        bne     @lru
        lda     a:TBOT
        sta     a:KEYS,x
@have:  lda     a:CLOCK
        inc     a
        sta     a:CLOCK
        sta     a:AGES,x
        txa                     ; slot*2 -> first tile = POOL_FIRST + slot*5
        lsr     a
        sta     a:TSLOT
        asl     a
        asl     a
        clc
        adc     a:TSLOT
        adc     #POOL_FIRST
        sta     a:TTILE
        ; bottom row: 5 consecutive pool tiles
        ldy     a:TBOT
        sep     #$20
        ldx     #5
@cell:  sta     a:$0000,y
        inc     a
        iny
        iny
        dex
        bne     @cell
        ; row above (the old dakuten row): blank
        rep     #$20
        lda     a:TBOT
        sec
        sbc     #$40
        tay
        sep     #$20
        lda     #$60
        ldx     #5
@top:   sta     a:$0000,y
        iny
        iny
        dex
        bne     @top
        ; queue the upload: vram = CHRBASE + tile*8, src = $8000 + id*40
        lda     #1
        sta     a:LOCK
        rep     #$20
        lda     a:TTILE         ; vram = CHRBASE + tile*8
        asl     a
        asl     a
        asl     a
        clc
        adc     a:CHRBASE
        sta     a:TTILE
        lda     a:TID           ; src = $8000 + id*40 (id*32 + id*8)
        asl     a
        asl     a
        asl     a
        sta     a:TSLOT
        asl     a
        asl     a
        clc
        adc     a:TSLOT
        adc     #$8000
        sta     a:TID
        jsr     enqueue
        sep     #$20
        stz     a:LOCK
        rep     #$30
        ply
        plx
        plp
        plb
        rtl

; ---- enqueue: queue (vram = TTILE, src = TID) unless already queued (then refresh its stamp).
; Call with JSR, DB = $7E, LOCK = 1, A = 16. Clobbers A/X/Y.
.a16
.i16
enqueue:
        ldx     #0
        ldy     a:COUNT
        tya
        and     #$00FF
        tay
        beq     @add
@dup:   lda     a:QUEUE,x
        cmp     a:TTILE
        bne     @ndup
        lda     a:QUEUE+2,x
        cmp     a:TID
        beq     @stamp
@ndup:  inx
        inx
        inx
        inx
        inx
        inx
        dey
        bne     @dup
@add:   sep     #$20
        lda     a:COUNT
        cmp     #QMAX
        bcs     @full
        inc     a:COUNT
        rep     #$20            ; x = COUNT*6 already from the scan
        lda     a:TTILE
        sta     a:QUEUE,x
        lda     a:TID
        sta     a:QUEUE+2,x
@stamp: sep     #$20
        lda     f:FRAME
        sta     a:QUEUE+4,x
@full:  rep     #$20
        rts

; ---- menu lists: X = record, Y = offset, A16 = bottom-row base, CHRBASE and TATTR set by the caller; DB = $7E ---
; Returns with Y += 10 and the 5 cells' attribute bytes (both rows) set to TATTR, as the original loops left them.
.a16
.i16
list_common:
        sta     f:L7E+TSCR
        phy
        tya
        clc
        adc     f:L7E+TSCR
        tay
        sep     #$20
        jsl     draw_name
        lda     f:L7E+TATTR     ; attributes, as the original loop wrote them
        ldx     #5
@attr:  sta     a:$0001,y
        iny
        iny
        dex
        bne     @attr
        rep     #$20
        tya
        sec
        sbc     #$40+10         ; row above, first cell (never $FFxx,y: that would carry into bank $7F)
        tay
        sep     #$20
        lda     f:L7E+TATTR
        ldx     #5
@attr2: sta     a:$0001,y
        iny
        iny
        dex
        bne     @attr2
        rep     #$20
        pla
        clc
        adc     #10
        tay
        sep     #$20
        rtl

; set CHRBASE = A16, TATTR = DP byte at X (A = 8 on return)
.a16
set_ctx:
        sta     f:L7E+CHRBASE
        sep     #$20
        rtl

; $02:E1A7 (pitcher lists, BG3 chr $2000): record in $66, bottom row $C000,y, attr $28, counter $3E
.a8
site_lineup:
        lda     $28
        sta     f:L7E+TATTR
        rep     #$20
        lda     #$2000
        jsl     set_ctx
        rep     #$20
        lda     #$C000
        jsl     list_common
        stz     $3E
        rep     #$20
        lda     $66
        clc
        adc     #10
        tax
        sep     #$20
        rtl

; $02:E29E (batting order, BG3 chr $2000): record in $38, bottom row $C084,y, attr $28
.a8
site_order:
        lda     $28
        sta     f:L7E+TATTR
        rep     #$20
        lda     #$2000
        jsl     set_ctx
        rep     #$20
        ldx     $38
        lda     #$C084
        jsl     list_common
        stz     $3E
        rep     #$20
        lda     $38
        clc
        adc     #10
        tax
        sep     #$20
        rtl

; $04:E7E5 (in-game bench list, BG3 chr $4000): record in $20, bottom row $CA84,y, attr $22, counter $3E
.a8
site_bench:
        lda     $22
        sta     f:L7E+TATTR
        rep     #$20
        lda     #$4000
        jsl     set_ctx
        rep     #$20
        ldx     $20
        lda     #$CA84
        jsl     list_common
        stz     $3E
        rep     #$20
        lda     $20
        clc
        adc     #10
        tax
        sep     #$20
        rtl

; ---- $04:D748 (in-game batter/pitcher panel): Y = record, X = offset, bottom row $C104,x ---------------------
.a8
.i16
site_panel:
        rep     #$20
        lda     #$4000
        sta     f:L7E+CHRBASE
        phx
        phy
        txa
        clc
        adc     #$C104
        pha
        tya
        tax
        ply
        sep     #$20
        jsl     draw_name
        ; panel label tiles $C5-$C9 (ERA left/right, HR, then the original ゜ and ● low planes): strip id LABELS
        phb
        pea     $7E7E
        plb
        plb
        lda     #1
        sta     a:LOCK
        rep     #$20
        lda     #$4000+$C5*8
        sta     a:TTILE
        lda     #$8000+LABELS*40
        sta     a:TID
        jsr     enqueue
        sep     #$20
        stz     a:LOCK
        plb
        rep     #$20
        ply
        plx
        sep     #$20
        rtl
