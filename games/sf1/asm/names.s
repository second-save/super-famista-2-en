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
        jml     m7_name         ; $21:8018 newspaper: $05:C223 name cells
        jml     m7_line         ; $21:801C newspaper: $05:C269 text lines
        jml     m7_reset        ; $21:8020 newspaper: $05:C1F1 page build start
        jml     m7_frame        ; $21:8024 newspaper: $05:AFB5 per frame while the page is up (JML, not JSL)
        jml     m7_engine       ; $21:8028 sprite engine end $03:8219 (JML, not JSL)
        jml     m7_banner       ; $21:802C newspaper headline: $05:B852
        jml     m7_frame1       ; $21:8030 newspaper: $05:B313 per frame, 1-player page (JML, not JSL)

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
        jsr     m7_nmi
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

; ==== Post-game newspaper: Mode 7 page built by bank $05 (games/sf1/paper.py, docs/re/sf1.md) ================
; The page has 256 tiles in all, so names (and the stadium / manager name) are sprites made from the name
; strips: 3 per name (16x16 + 16x16 + 8x8 = 40 px), OBJ chr at VRAM word $6000 (the page's OBSEL), shown only in
; the page's default view (zoom $8000, angle 0: sprites can't follow a zoom or a rotation). Text lines
; ($05:C269) are 10-tile 8bpp images in bank $3F, DMA'd into the page's freed kana tiles.
M7ACT    = $3B00            ; 1 from a page build on: NMI jobs run (WRAM $7E:3B00-$3BFF, unused on the page)
M7N      = $3B02            ; entries recorded, x4
M7UP     = $3B04            ; entries whose strip is in VRAM, x4
M7CLR    = $3B06            ; OBJ chr cleared, in 1 KB steps (16 = VRAM words $6000-$7FFF)
M7TQ     = $3B08            ; text uploads queued, x6
M7TD     = $3B0A            ; text uploads done, x6
M7ON     = $3B0C            ; NMIs left before m7_engine stops re-applying our sprites (m7_frame re-arms it)
M7RH     = $3B0E            ; NMI: next entry (x4) to re-upload
M7VW     = $3B10            ; main: 0 = the page is in its default view (1:1, not rotated)
M7K      = $3B12            ; main scratch: entry x4
M7SX     = $3B14
M7SY     = $3B16
M7I      = $3B18            ; main scratch: sprite index
M7T      = $3B1A            ; main scratch: OBJ tile (bit 8 = second name table)
M7SZ     = $3B1C            ; main scratch: 2 = 16x16, 0 = 8x8
M7V      = $3B1E
M7HB     = $3B1F
M7NJ     = $3BF8            ; NMI scratch
M7NV     = $3BFA
M7NS     = $3BFC
M7LIST   = $3B20            ; M7MAX x (map offset, id)
M7MAX    = 42
M7TXT    = $3BD0            ; 6 x (vram word, source, bytes)
OAM      = $0A00            ; the game's OAM buffer (DMA'd every NMI; high table at $0C00). Its sprite engine
SHADOW   = $3C00            ; ($03:8000) rebuilds it every other frame, so ours live in SHADOW ($7E:3C00-$3E1F)
                            ; and m7_copy puts them in after m7_frame and after every engine run (m7_engine)
LINE_GFX = $3F8000
STADIUM_ID = 504            ; pseudo ids: name strips of the 3 stadiums

; $05:C1F1 (page build start: LDX #0 / LDY #0)
.a8
.i16
m7_reset:
        php
        rep     #$30
        pha
        lda     #0
        sta     f:L7E+M7N
        sta     f:L7E+M7UP
        sta     f:L7E+M7CLR
        sta     f:L7E+M7TQ
        sta     f:L7E+M7TD
        ldx     #$021E          ; SHADOW: high table 0, every sprite at y = $E0
@z:     sta     f:L7E+SHADOW,x
        dex
        dex
        cpx     #$0200
        bcs     @z
        lda     #$E000
@y:     sta     f:L7E+SHADOW,x
        dex
        dex
        bpl     @y
        lda     #1
        sta     f:L7E+M7ACT
        pla
        plp
        ldx     #0
        ldy     #0
        rtl

; m7_add: record (Y = map offset, A16 = id); a cell drawn again gets the new id and is uploaded again.
.a16
.i16
m7_add:
        phx
        pha
        ldx     #0
@f:     txa
        cmp     f:L7E+M7N
        beq     @new
        tya
        cmp     f:L7E+M7LIST,x
        beq     @set
        inx
        inx
        inx
        inx
        bra     @f
@new:   cpx     #M7MAX*4
        bcs     @full
        tya
        sta     f:L7E+M7LIST,x
        pla
        sta     f:L7E+M7LIST+2,x
        txa
        clc
        adc     #4
        sta     f:L7E+M7N
        plx
        rts
@set:   pla
        sta     f:L7E+M7LIST+2,x
        txa
        cmp     f:L7E+M7UP
        bcs     @ok
        sta     f:L7E+M7UP
@ok:    plx
        rts
@full:  pla
        plx
        rts

; $05:C223 (5-cell name loop, JSL / RTS): X = record (DB), Y = map offset (DB:$C000,y; mark row $BF80,y).
; English record -> its id; the stadium record ($7E:2D00, katakana) -> a stadium strip. Cells and marks blank.
; Out as the loop left them: X += 10, Y += 5, $3E = 0.
.a8
.i16
m7_name:
        php
        rep     #$30
        phx
        phy
        lda     a:$0000,x
        bmi     @id
        and     #$00FF
        ldx     #STADIUM_ID
        cmp     #$47            ; ドーム
        beq     @have
        inx
        cmp     #$52            ; マリン
        beq     @have
        inx
        cmp     #$2B            ; ろっこう
        beq     @have
        bra     @blank
@id:    and     #$01FF
        tax
@have:  txa
        jsr     m7_add
@blank: sep     #$20
        lda     #$01
        ldx     #5
@b:     sta     a:$C000,y
        sta     a:$BF80,y
        iny
        dex
        bne     @b
        rep     #$30
        ply
        plx
        txa
        clc
        adc     #10
        tax
        tya
        clc
        adc     #5
        tay
        plp
        stz     $3E
        rtl

; $05:C269 (10-cell line copy, JSL / RTS): X = offset in the $05:C55D table (20 per line), Y = map offset.
; Known places (m7_slots) get their pool tiles and a queued image upload; the rest of the 10 cells blank.
; Out as the loop left them: X += 20, Y += 10, $60 = 0.
.a8
.i16
m7_line:
        php
        rep     #$30
        phx
        phy
        lda     #0
        sta     f:L7E+M7SX      ; tiles to use (0 = unknown place: all blank)
        ldx     #0
@s:     lda     f:m7_slots,x
        bne     @sk
        brl     @raw
@sk:
        cmp     1,s             ; map offset
        beq     @found
        txa
        clc
        adc     #6
        tax
        bra     @s
@found: lda     f:m7_slots+2,x
        sta     f:L7E+M7SY      ; first pool tile
        lda     f:m7_slots+4,x
        sta     f:L7E+M7SX
        lda     f:L7E+M7TQ
        cmp     #6*6
        bcs     @cells
        tax
        lda     f:L7E+M7SY      ; vram word = tile * 64
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        sta     f:L7E+M7TXT,x
        lda     3,s             ; table offset * 32 = line * 640
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        clc
        adc     #.loword(LINE_GFX)
        sta     f:L7E+M7TXT+2,x
        lda     f:L7E+M7SX
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        sta     f:L7E+M7TXT+4,x
        txa
        clc
        adc     #6
        sta     f:L7E+M7TQ
@cells: lda     1,s
        tay
        sep     #$20
        ldx     #10
@c:     lda     f:L7E+M7SX
        beq     @bl
        dec     a
        sta     f:L7E+M7SX
        lda     f:L7E+M7SY
        sta     a:$C000,y
        inc     a
        sta     f:L7E+M7SY
        bra     @nx
@bl:    lda     #$01
        sta     a:$C000,y
@nx:    iny
        dex
        bne     @c
        bra     @out
.a16
@raw:   lda     3,s             ; not a text place: the line's own tile codes, marks dropped (line 37, the
        tax                     ; season record: digits + the W/L tiles $69/$6A at $021B)
        lda     1,s
        tay
        sep     #$20
        lda     #10
        sta     f:L7E+M7SX
@r:     lda     f:$05C55D,x
        sta     a:$C000,y
        inx
        inx
        iny
        lda     f:L7E+M7SX
        dec     a
        sta     f:L7E+M7SX
        bne     @r
@out:   rep     #$30
        ply
        plx
        txa
        clc
        adc     #20
        tax
        tya
        clc
        adc     #10
        tay
        plp
        stz     $60
        rtl

m7_slots:
        .include "m7slots.inc"  ; map offset, first pool tile, tiles (from paper.SLOTS); 0 ends
        .word   0

m7_tiles:                       ; OBJ tile of entry k: 3 names per 16-tile row, every other row (16x16 bottoms)
.repeat M7MAX, k
        .word   (k / 24) * 256 + ((k .mod 24) / 3) * 32 + (k .mod 3) * 5
.endrep
m7_hmask:
        .byte   $FC, $F3, $CF, $3F
m7_zero:
        .word   0

; The page's interactive step has two versions: WATCH ($05:AFA4, view steps $05:AE37) and the 1-player modes
; ($05:B2FD, steps $05:B170; seen with DP $1E = 1, the player's team lost).
; $05:AFB5 (JML; was JSR $B0C6 / RTS)
m7_frame:
        php
        rep     #$20
        lda     $08             ; zoom ($8000 = 1:1)
        eor     #$8000
        ora     $06             ; angle
        sta     f:L7E+M7VW
        plp
        jsr     m7_tick
        jml     $05B0C6

; $05:B313 (JML; was LDX $0254 / STX $10 / RTS), X16
m7_frame1:
        php
        rep     #$20
        lda     f:$000288       ; zoom x ($0400 = 1:1, the reset button's value)
        eor     #$0400
        sta     f:L7E+M7VW
        lda     f:$00028C       ; zoom y
        eor     #$0400
        ora     f:L7E+M7VW
        sta     f:L7E+M7VW
        lda     $04             ; angle (DP byte $04)
        and     #$00FF
        ora     f:L7E+M7VW
        sta     f:L7E+M7VW
        plp
        jsr     m7_tick
        ldx     a:$0254
        stx     $10
        jml     $05B318         ; its RTS

; m7_tick: every frame the page is up and can be scrolled: our sprites, or hidden while zoomed or rotated
; (M7VW != 0, set by the caller from its handler's zoom and angle).
m7_tick:
        php
        rep     #$30
        pha
        phx
        phy
        phb
        pea     $7E7E
        plb
        plb
        lda     #4
        sta     a:M7ON
        lda     a:M7VW
        bne     @off
        jsr     m7_oam
        jsr     m7_copy
        bra     @ret
@off:   sep     #$20
        jsr     m7_hide
@ret:   rep     #$30
        plb
        ply
        plx
        pla
        plp
        rts

; m7_oam: our sprites from the entries uploaded so far. Page px -> screen: p - scroll (the matrix is 1:1 in the
; default view: checked on a scrolled page, 2026-12-08).
.a16
.i16
m7_oam:
        stz     a:M7I
        stz     a:M7K
@e:     lda     a:M7K
        cmp     a:M7UP
        bcc     @do
        brl     @rest
@do:    lsr     a
        tax
        lda     f:m7_tiles,x
        sta     a:M7T
        ldx     a:M7K
        lda     a:M7LIST,x
        and     #$007F
        asl     a
        asl     a
        asl     a
        sta     a:M7SX
        lda     a:$0250         ; BG1 H scroll
        jsr     m7_s13
        eor     #$FFFF
        sec
        adc     a:M7SX          ; page x - scroll
        sta     a:M7SX
        clc
        adc     #40
        cmp     #296            ; -40 <= x <= 255
        bcs     @hid
        lda     a:M7LIST,x
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        and     #$FFF8          ; (offset >> 7) * 8
        sta     a:M7SY
        lda     a:$0254         ; BG1 V scroll
        jsr     m7_s13
        eor     #$FFFF          ; -scroll - 1: OBJ line = Y + 1
        clc
        adc     a:M7SY
        sta     a:M7SY
        clc
        adc     #8
        cmp     #232            ; -8 <= y <= 223
        bcc     @show
@hid:   lda     #$00E0
        sta     a:M7SY
        stz     a:M7SX
@show:  lda     #2
        sta     a:M7SZ
        lda     a:M7SX
        jsr     m7_emit
        inc     a:M7T
        inc     a:M7T
        lda     a:M7SX
        clc
        adc     #16
        jsr     m7_emit
        inc     a:M7T
        inc     a:M7T
        stz     a:M7SZ
        lda     a:M7SX
        clc
        adc     #32
        jsr     m7_emit
        lda     a:M7K
        clc
        adc     #4
        sta     a:M7K
        brl     @e
@rest:  lda     #$00E0          ; the page uses no other sprites
        sta     a:M7SY
@r:     lda     a:M7I
        cmp     #128
        bcs     @done
        stz     a:M7SZ
        lda     #0
        jsr     m7_emit
        bra     @r
@done:  rts

; m7_s13: A16 = a Mode 7 scroll value (13-bit signed) -> sign-extended to 16 bits.
.a16
m7_s13:
        and     #$1FFF
        cmp     #$1000
        bcc     @p
        ora     #$E000
@p:     rts

; m7_emit: sprite M7I at x = A16 (9 bits), y = M7SY, tile M7T, size M7SZ; M7I += 1. DB = $7E.
.a16
.i16
m7_emit:
        pha
        lda     a:M7I
        asl     a
        asl     a
        tax
        pla
        sep     #$20
        sta     a:SHADOW,x
        xba
        and     #$01            ; x bit 8
        ora     a:M7SZ
        sta     a:M7V
        lda     a:M7SY
        sta     a:SHADOW+1,x
        lda     a:M7T
        sta     a:SHADOW+2,x
        lda     a:M7T+1
        ora     #$30            ; priority 3, palette 0 (CGRAM 129 = the page's ink grey)
        sta     a:SHADOW+3,x
        rep     #$20
        lda     a:M7I
        lsr     a
        lsr     a
        tay                     ; high table byte
        lda     a:M7I
        and     #$0003
        tax                     ; pair in that byte
        sep     #$20
        lda     a:SHADOW+$200,y
        and     f:m7_hmask,x
        sta     a:M7HB
        lda     a:M7V
@sh:    cpx     #0
        beq     @put
        asl     a
        asl     a
        dex
        bra     @sh
@put:   ora     a:M7HB
        sta     a:SHADOW+$200,y
        rep     #$20
        inc     a:M7I
        rts


; m7_hide: y = $E0 for our sprites (3 per entry). Any DB, M = 8.
.a8
.i16
m7_hide:                        ; y = $E0 for our sprites, in SHADOW and OAM. Any DB (m7_frame, zoomed or rotated).
        php
        rep     #$30
        lda     f:L7E+M7N       ; entries x4 -> sprites x4 = entries * 12
        pha
        asl     a
        clc
        adc     1,s
        sta     1,s
        ldx     #0
@h:     txa
        cmp     1,s
        bcs     @x
        sep     #$20
        lda     #$E0
        sta     f:L7E+SHADOW+1,x
        sta     f:OAM+1,x
        rep     #$20
        inx
        inx
        inx
        inx
        bra     @h
@x:     pla
        plp
        rts

; m7_copy: SHADOW -> the game's OAM buffer (all 128 sprites + high table; the page has no others). A/X/Y 16.
.a16
.i16
m7_copy:
        phb
        ldx     #SHADOW
        ldy     #OAM
        lda     #$021F
        .byte   $54, $7E, $7E   ; MVN $7E -> $7E
        plb
        rts

; $05:B852 (headline DMA, A16): source = $C000 + 22 tiles * image, image = 優勝 ($2692 = $0D) 4, else
; loss ($1D bit 8) * 2 + big margin ($1B bit 8), as the game picked its 快/大/惜/完/優 + 勝/敗 glyphs.
.a16
.i16
m7_banner:
        lda     #$C000
        pha
        lda     $1D
        and     #$0100
        beq     @w
        lda     1,s
        clc
        adc     #2*$580
        sta     1,s
@w:     lda     $1B
        and     #$0100
        beq     @t
        lda     1,s
        clc
        adc     #$580
        sta     1,s
@t:     lda     a:$2692
        and     #$00FF
        cmp     #$000D
        bne     @st
        lda     #$C000+4*$580
        sta     1,s
@st:    pla
        sta     a:$0022
        rtl

; $03:8219 (the sprite engine's end: STX $5E / SEP #$20, then RTS at $821D): put our sprites back in while the
; page is up. A16 X16.
.a16
.i16
m7_engine:
        stx     $5E
        php
        rep     #$30
        pha
        phx
        phy
        lda     f:L7E+M7ON
        and     #$00FF
        cmp     #3              ; the page ran within the last NMI or two (not the screen after it)
        bcc     @x
        jsr     m7_copy
@x:     ply
        plx
        pla
        plp
        sep     #$20
        jml     $03821D

; NMI (from nmi_hook, after the channel 0 registers were saved; A8 X16, DB = 0): hide our sprites once the page
; is gone, then one job: a text line image, else 1 KB of OBJ chr clear, else up to 4 name strips.
.a8
.i16
m7_nmi:
        lda     f:L7E+M7ON      ; countdown only: once m7_engine stops copying, the game's engine clears them
        beq     @act
        dec     a
        sta     f:L7E+M7ON
@act:   lda     f:L7E+M7ACT
        bne     @go
        rts
@go:    rep     #$20
        lda     f:L7E+M7TD
        cmp     f:L7E+M7TQ
        bcs     @clear
        tax
        clc
        adc     #6
        sta     f:L7E+M7TD
        lda     f:L7E+M7TXT,x
        sta     $2116
        lda     f:L7E+M7TXT+2,x
        sta     $4302
        lda     f:L7E+M7TXT+4,x
        sta     $4305
        sep     #$20
        lda     #$80
        sta     $2115
        stz     $4300
        lda     #$19            ; Mode 7 chr = VRAM high bytes
        sta     $4301
        lda     #^LINE_GFX
        sta     $4304
        lda     #$01
        sta     $420B
        rts
.a16
@clear: lda     f:L7E+M7CLR
        cmp     #16
        bcs     @names
        inc     a
        sta     f:L7E+M7CLR
        dec     a
        xba
        asl     a               ; n * $200 words
        clc
        adc     #$6000
        sta     $2116
        lda     #.loword(m7_zero)
        sta     $4302
        lda     #$0400
        sta     $4305
        sep     #$20
        lda     #$80
        sta     $2115
        lda     #$09            ; fixed source, $2118/$2119
        sta     $4300
        lda     #$18
        sta     $4301
        lda     #^m7_zero
        sta     $4304
        lda     #$01
        sta     $420B
        rts
.a16
@names: lda     #4
        sta     f:L7E+M7NJ
@n:     lda     f:L7E+M7UP
        cmp     f:L7E+M7N
        bcc     @one
        lda     f:L7E+M7ON      ; all uploaded: while the page is up, re-upload one strip per NMI (an upload
        and     #$00FF          ; right after the page build can land outside vblank and be dropped)
        bne     @heal
        brl     @end
@heal:  lda     #1
        sta     f:L7E+M7NJ
        lda     f:L7E+M7RH
        cmp     f:L7E+M7N
        bcc     @hx
        lda     #0
@hx:    tax
        clc
        adc     #4
        sta     f:L7E+M7RH
        bra     @up
@one:   tax
        clc
        adc     #4
        sta     f:L7E+M7UP
@up:    txa
        lsr     a
        phx
        tax
        lda     f:m7_tiles,x    ; OBJ tile -> VRAM word $6000 + tile * 16
        plx
        asl     a
        asl     a
        asl     a
        asl     a
        clc
        adc     #$6000
        sta     f:L7E+M7NV
        lda     f:L7E+M7LIST+2,x
        asl     a               ; src = $8000 + id * 40
        asl     a
        asl     a
        sta     f:L7E+M7NS
        asl     a
        asl     a
        clc
        adc     f:L7E+M7NS
        adc     #$8000
        sta     f:L7E+M7NS
        ldy     #5
@t:     lda     f:L7E+M7NV
        sta     $2116
        clc
        adc     #16
        sta     f:L7E+M7NV
        lda     f:L7E+M7NS
        sta     $4302
        clc
        adc     #8
        sta     f:L7E+M7NS
        lda     #8
        sta     $4305
        sep     #$20
        stz     $2115           ; low bytes only: bitplane 0 (colour 1)
        stz     $4300
        lda     #$18
        sta     $4301
        lda     #GFX_BANK
        sta     $4304
        lda     #$01
        sta     $420B
        rep     #$20
        dey
        bne     @t
        lda     f:L7E+M7NJ
        dec     a
        sta     f:L7E+M7NJ
        beq     @end
        brl     @n
@end:   sep     #$20
        lda     #$80
        sta     $2115
        rts
