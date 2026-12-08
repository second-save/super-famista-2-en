; Super Famista 1 English names: draw each player name from a pre-rendered 40 px strip (5 tiles, 1bpp) into a
; pool of BG3 font tiles ($61-$C4, the kana the English build no longer needs). Placed at $21:8000 (file 0x108000).
; Name strips: bank $20, $8000 + id*40 (8 rows x 5 tiles, low bitplane only; high bitplane stays 0 in VRAM).
; Record name bytes in the English ROM: byte0 = id low, byte1 = $80 | id high, bytes 2-9 = 0.
.p816
.smart +

POOL_FIRST = $61
SLOTS      = 20
GFX_BANK   = $20
STRIPS     = GFX_BANK * $10000 + $8000   ; name strip 0, 40 bytes each
; work area $7E:3800-$3AFF: zero in every WRAM snapshot of menus, draft, all-star and a whole COM game
; (docs/re/sf1.md). Not $7E:7D00-$7FFF: the field view keeps its 128-wide BG2 map there. Used with DB = $7E.
LOCK       = $3A00            ; 1 while the main loop edits the queue
COUNT      = $3A01            ; queued uploads
CHRBASE    = $3A02            ; BG3 chr base (VRAM word) for the current draw
TID        = $3A04            ; scratch: name id
TTILE      = $3A06            ; scratch: first pool tile
TSLOT      = $3A08            ; scratch
TBOT       = $3A0A            ; scratch: bottom-row buffer address
TSCR       = $3A0C            ; scratch: list base address
TATTR      = $3A0E            ; list attribute byte for the current list draw
QUEUE      = $3800            ; 24 x QSIZE: vram word addr, src addr, frame stamp, pad, buffer addr, first tile
QSIZE      = 10               ; (to $38EF)
TTN        = $3954            ; scratch: first tile number of the slot being drawn
QMAX       = 24
QSTALE     = 8               ; drop entries queued more than this many frames ago (screen may have changed)
KEYS       = $3AA0            ; 20 x 16-bit: bottom-row buffer address that owns the slot
AGES       = $3AC8            ; 20 x 16-bit: last use
CLOCK      = $3AF0
TRET       = $3AF2            ; NMI tail: saved return address (3 bytes)
IDS        = $3900            ; 20 x 16-bit: name id each slot shows (for fontfix and the refresh)
VRS        = $3928            ; 20 x 16-bit: VRAM word address of each slot's first tile
RR         = $3950            ; refresh: next slot (round robin, NMI only)
TRR        = $3952            ; refresh scratch (NMI only)
FRAME      = $010C            ; the game's NMI counter (8-bit, bank 0)
L7E        = $7E0000          ; add to a low word for a long address (NMI runs with DB = 0)

.segment "CODE"
        jml     nmi_hook        ; $21:8000
        jml     site_generic    ; $21:8004 (every 5-cell list loop; build/sites.inc)
        jml     site_panel      ; $21:8008
        jml     site_rom        ; $21:800C
        jml     fontfix         ; $21:8010
        jml     lzhook          ; $21:8014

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
@go:
        rep     #$20           ; main code pre-loads channel 0 and NMI fires it later: save $4300-$4307, restore after
        lda     $4306
        pha
        lda     $4300
        pha
        lda     $4302
        pha
        lda     $4304
        pha
        sep     #$20
        ldx     #6              ; per-NMI budget: 6 x 40 bytes (12 overran vblank on the draft list)
@next:  lda     f:L7E+COUNT
        beq     @done
        dec     a
        sta     f:L7E+COUNT
        phx
        rep     #$20
        and     #$00FF
        asl     a
        sta     f:L7E+TRR       ; NMI scratch only: main code may be mid-way through TSCR
        asl     a
        asl     a
        adc     f:L7E+TRR       ; index * QSIZE (10)
        tax
        sep     #$20
        lda     a:FRAME
        sec
        sbc     f:L7E+QUEUE+4,x
        cmp     #QSTALE+1
        bcs     @drop
        rep     #$20            ; still on screen? its first cell must still hold its tile (else the screen
        lda     f:L7E+QUEUE+6,x ; changed and these tiles now belong to something else)
        phx
        tax
        lda     f:L7E,x
        plx
        and     #$03FF
        cmp     f:L7E+QUEUE+8,x
        sep     #$20
        beq     @fresh
@drop:  plx                     ; stale or gone: drop it, budget unchanged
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
        brl     @restore
@done:  ; refresh: re-upload one slot per NMI while its first tile is still in the tilemap buffer, so a font
        ; reload or a deferred font copy that overwrote the pool heals within SLOTS frames.
        rep     #$30
        phy
        lda     f:L7E+RR
        inc     a
        cmp     #SLOTS
        bcc     @rr
        lda     #0
@rr:    sta     f:L7E+RR
        asl     a
        tax                     ; slot*2
        lda     f:L7E+KEYS,x
        beq     @rdone
        tay
        lda     f:L7E+RR
        asl     a
        asl     a
        clc
        adc     f:L7E+RR
        adc     #POOL_FIRST
        sta     f:L7E+TRR       ; the slot's first tile
        phx                     ; all 5 cells must still hold the slot's tiles (10-bit), or a stale key that
        tyx                     ; happens to match one byte of an unrelated map would write into its tiles
        ldy     #5
@chk:   lda     f:L7E,x
        and     #$03FF
        cmp     f:L7E+TRR
        bne     @nomatch
        inc     a
        sta     f:L7E+TRR
        inx
        inx
        dey
        bne     @chk
        plx
        bra     @match
@nomatch:
        plx
        bra     @rdone
@match:
        lda     f:L7E+VRS,x
        bmi     @rdone          ; bit 15: graphics loaded since it was drawn (lzhook)
        sta     $2116
        lda     f:L7E+IDS,x
        and     #$01FF
        asl     a
        asl     a
        asl     a
        sta     f:L7E+TRR
        asl     a
        asl     a
        clc
        adc     f:L7E+TRR
        adc     #$8000
        sta     $4302
        lda     #40
        sta     $4305
        sep     #$20
        stz     $2115
        lda     #GFX_BANK
        sta     $4304
        stz     $4300
        lda     #$18
        sta     $4301
        lda     #$01
        sta     $420B
        lda     #$80
        sta     $2115
@rdone: rep     #$30
        ply
@restore:
        rep     #$20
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
        sta     f:L7E+TRR       ; A is restored by the PLA at $85C9 anyway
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
        lda     a:$0000,x
        bra     draw_common
; draw_id: same, but A16 = the record's first name word (id | $8000), for names read from elsewhere (ROM)
.a16
draw_id:
        phb
        php
        rep     #$30
        phx
        phy
        pea     $7E7E
        plb
        plb
draw_common:
        sty     a:TBOT
        bit     #$8000
        bne     @eng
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
        lda     a:TID
        sta     a:IDS,x
        txa                     ; slot*2 -> first tile = POOL_FIRST + slot*5
        lsr     a
        sta     a:TSLOT
        asl     a
        asl     a
        clc
        adc     a:TSLOT
        adc     #POOL_FIRST
        sta     a:TTILE
        sta     a:TTN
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
        lda     a:TSLOT         ; still the slot here
        asl     a
        tax
        lda     a:TTILE
        sta     a:VRS,x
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
@ndup:  txa
        clc
        adc     #QSIZE
        tax
        dey
        bne     @dup
@add:   sep     #$20
        lda     a:COUNT
        cmp     #QMAX
        bcs     @full
        inc     a:COUNT
        rep     #$20            ; x = COUNT*QSIZE already from the scan
        lda     a:TTILE
        sta     a:QUEUE,x
        lda     a:TID
        sta     a:QUEUE+2,x
@stamp: rep     #$20            ; (re)bind to where it is drawn now: the NMI checks that cell before uploading
        lda     a:TBOT
        sta     a:QUEUE+6,x
        lda     a:TTN
        sta     a:QUEUE+8,x
        sep     #$20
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

; ---- site_generic: every 5-cell name loop `LDA #5 / STA $3E / LDA $0000,x ...` (38 bytes) is replaced by
; `JSL site_generic / JMP loop_end`. The JSL return address picks the SITES entry (build/sites.inc, generated by
; build_sf1.py): key (return address low word), bottom-row base, BG3 chr base, attr mode (0 = DP byte, 1 = imm), value.
; In: X = record, Y = offset, M = 8, X = 16. Out: Y += 10, X = record + 10, $3E = 0, as the loop left them.
SITE_SIZE = 8
.a8
.i16
site_generic:
        phx                     ; record
        rep     #$20
        lda     3,s             ; our return address, low word (above the PHX)
        sta     f:L7E+TSCR
        ldx     #0
@find:  lda     f:sites,x
        cmp     f:L7E+TSCR
        beq     @found
        txa
        clc
        adc     #SITE_SIZE
        tax
        cpx     #SITES_END-sites
        bne     @find
        plx                     ; unknown site (build bug): leave the cells as they are
        sep     #$20
        rtl
@found: lda     f:sites+4,x
        sta     f:L7E+CHRBASE
        sep     #$20
        lda     f:sites+6,x     ; attr mode
        bne     @imm
        rep     #$20            ; DP byte: read D + value from bank 0
        lda     f:sites+7,x
        and     #$00FF
        sta     f:L7E+TSCR
        tdc
        clc
        adc     f:L7E+TSCR
        phx
        tax
        sep     #$20
        lda     f:$000000,x
        plx
        bra     @set
@imm:   lda     f:sites+7,x
@set:   sta     f:L7E+TATTR
        rep     #$20
        lda     f:sites+2,x     ; bottom-row base
        plx                     ; record
        phx
        jsl     list_common
        stz     $3E
        rep     #$20
        pla
        clc
        adc     #10
        tax
        sep     #$20
        rtl

; ---- $02:FD02: names read from the ROM roster via [$60],y; X = top-row buffer address, bottom row = X + $40,
; attribute $20, chr $2000. Out: X += 10, Y += 10, $3E = 0 (the loop's exit state; resumes at $FD26).
.a8
.i16
site_rom:
        phx
        phy
        rep     #$20
        txa
        clc
        adc     #$40
        sta     f:L7E+TSCR      ; bottom row
        lda     #$2000
        sta     f:L7E+CHRBASE
        lda     [$60],y         ; first name word (id | $8000)
        pha
        lda     f:L7E+TSCR
        tay
        pla
        jsl     draw_id
        sep     #$20
        lda     #$20
        ldx     #5
@a1:    sta     a:$0001,y       ; bottom row attributes
        iny
        iny
        dex
        bne     @a1
        rep     #$20
        lda     3,s             ; saved X = top row
        tay
        sep     #$20
        lda     #$20
        ldx     #5
@a2:    sta     a:$0001,y
        iny
        iny
        dex
        bne     @a2
        stz     $3E
        rep     #$20
        pla
        clc
        adc     #10
        tay
        pla
        clc
        adc     #10
        tax
        sep     #$20
        rtl

; ---- $04:BEAE: the BG3 font loader's `JSL decompress / RTL`. Its callers DMA the buffer (DB:$C000) straight to
; VRAM, over pool tiles whose strips were already uploaded (draft round 2 showed kana): write every slot's strip
; into the buffer first. In: M = 8, X = 16, DB = buffer bank.
.a8
.i16
fontfix:
        jsl     $04C5A3
        php
        rep     #$30
        phx
        phy
        ldx     #0              ; slot*2
@slot:  lda     f:L7E+KEYS,x
        beq     @next
        phx
        txa
        lsr     a
        sta     f:L7E+TSCR      ; slot
        asl     a
        asl     a
        clc
        adc     f:L7E+TSCR      ; slot*5
        adc     #POOL_FIRST
        asl     a
        asl     a
        asl     a
        asl     a
        tay                     ; buffer offset of the slot's first tile
        lda     f:L7E+IDS,x
        and     #$01FF
        asl     a
        asl     a
        asl     a
        sta     f:L7E+TSCR      ; id*8
        asl     a
        asl     a
        clc
        adc     f:L7E+TSCR      ; id*40
        tax
        sep     #$20
        lda     #40
        pha
@byte:  lda     f:STRIPS,x
        sta     a:$C000,y       ; low bitplane, as the NMI upload writes it
        inx
        iny
        iny
        lda     1,s
        dec     a
        sta     1,s
        bne     @byte
        pla
        rep     #$20
        plx
        lda     f:L7E+VRS,x     ; its strip is in the font now: self-heal may restore it again
        and     #$7FFF
        sta     f:L7E+VRS,x
@next:  inx
        inx
        cpx     #SLOTS*2
        bne     @slot
        ply
        plx
        plp
        rtl

; ---- $04:C5A3 entry (every LZ load): other graphics may now own the pool's VRAM (a mode 3/4 screen's 8bpp
; tiles), so self-heal is off for every slot until it is drawn again (draw_common) or the font reloads (fontfix).
lzhook:
        stz     $60
        stz     $61
        php
        rep     #$30
        pha
        phx
        ldx     #SLOTS*2-2
@off:   lda     f:L7E+VRS,x
        ora     #$8000
        sta     f:L7E+VRS,x
        dex
        dex
        bpl     @off
        plx
        pla
        plp
        jml     $04C5A7

sites:
        .include "sites.inc"
SITES_END:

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
        rep     #$20
        ply
        plx
        sep     #$20
        rtl
