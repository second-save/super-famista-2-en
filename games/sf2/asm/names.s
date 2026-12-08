; Super Famista 2 English names. Placed at $23:8000 (file 0x118000).
; Each record's name bitmap (40x16, 10 tiles, filled by $02:ED7C) comes from a pre-rendered 160-byte image:
; bank $20 + n, $8000 + k*160, where the record's name bytes say byte2 = k (0-199), byte3 = $E0 | n.
; Records still holding kana codes (a name typed in by the player) or FFFF (kanji image) keep the original paths.
.p816
.smart +

IMG_BANK   = $20

.segment "CODE"
        jml     name_hook       ; $23:8000: from $02:ED86 (JML, not JSL)
        jml     prof1           ; $23:8004: JSL from $02:DC57 (profile screen)
        jml     prof2           ; $23:8008: JSL from $02:DCE0 (second profile view)
        jml     prof_cursor     ; $23:800C: JSL from $03:ED2D (profile cursor position)
        jml     draft_name      ; $23:8010: JSL from $02:BC0A (draft list name cells)
        jml     draft_name2     ; $23:8014: JSL from $02:BF05 (draft pick name cells)
        jml     draft_name3     ; $23:8018: JSL from $02:BD4B (draft lottery panel name cells)
        jml     draft_name4     ; $23:801C: JSL from $02:C0D7 (draft signed-player name cells)

; In: A 8-bit, X/Y 16-bit, Y = record base - $100 (the record is at $0100,y; DB = $7E). Out: JML to the original font / kanji path, or to $02:EE01
; (the loop tail) after copying the image to the record's bitmap at +$60.
.a8
.i16
name_hook:
        lda     $0103,y
        cmp     #$FF
        beq     @kanji
        cmp     #$E0
        bcs     @ours
        jml     $02ED8B         ; kana codes: original font path
@kanji: jml     $02EDCD         ; FFFF: original kanji image path
@ours:  and     #$03
        clc
        adc     #IMG_BANK
        phb
        pha                     ; source bank, pulled into DB below
        lda     $0102,y
        rep     #$20
        and     #$00FF
        asl
        asl
        asl
        asl
        asl
        sta     $00             ; k*32
        asl
        asl
        clc
        adc     $00             ; k*160
        clc
        adc     #$8000
        sta     $00
        tya
        clc
        adc     #$0160
        tax                     ; destination: record + $60 (Y = record - $100; bank $7E, long,x)
        ldy     $00
        lda     #80
        sta     $02
        sep     #$20
        plb
        rep     #$20
@copy:  lda     $0000,y
        sta     $7E0000,x
        inx
        inx
        iny
        iny
        dec     $02
        bne     @copy
        sep     #$20
        plb
        jml     $02EE01

; Hero profile values: throws ($38,y), bats ($3A,y), colour ($3C,y) as English words (games/sf2/text.py
; PROF_DATA) instead of the 16x16 glyphs. M/X 16-bit, DB = $7E, Y = hero data; X (prof1) = map base. Back with M
; 16-bit, X/Y kept; the hooks then branch to the original SEP #$20 / next code.
PROF_DATA  = $23F000
.a16
.i16
prof1:  phy                     ; 3,s = hero data
        phx                     ; 1,s = map base
        txa
        clc
        adc     #$0146
        tax
        lda     $0038,y
        jsr     prof_put
        lda     1,s
        clc
        adc     #$0206
        tax
        lda     3,s
        tay
        lda     $003A,y
        jsr     prof_put
        lda     1,s
        clc
        adc     #$02C6
        tax
        lda     3,s
        tay
        lda     $003C,y
        clc
        adc     #3
        jsr     prof_put
        plx
        ply
        rtl

prof2:  phy
        phx
        ldx     #$D358
        lda     $0038,y
        jsr     prof_put
        lda     3,s
        tay
        ldx     #$D3D8
        lda     $003A,y
        jsr     prof_put
        lda     3,s
        tay
        ldx     #$D458
        lda     $003C,y
        clc
        adc     #3
        jsr     prof_put
        plx
        ply
        rtl

; Profile cursor: the original brackets ($00:C7A6) frame one 16x16 glyph; on the value rows (table index >= 4, X =
; index*4) use $00:FD00, the same corners 16 px further out on each side, around the 6-cell word field.
prof_cursor:
        lda     f:$03ED3E,x     ; replaced: LDA $03ED3E,x / STA $0006,y
        sta     $0006,y
        lda     #$C7A6
        cpx     #$0010
        bcc     :+
        lda     #$FD00
:       sta     $0004,y
        rtl

; Draft list name: the original writes 5 font codes from the candidate record ($7E:4000 + $100 i, codes at +2) as
; BG3 tiles $200 + code. A tagged record (byte 3 = $E0 | n) instead shows its 40x16 image (bank $20 + n, $8000 +
; k*160), queued for the next NMI (DMA queue $0E00, 10-byte entries, end offset $0120) into BG3 tiles
; DRAFT_TILE + 10i (VRAM word = the screen's BG3 chr base + tile*8; tiles $346-$3BB = font codes $146-$1BB, old kana
; between the marked letters and the digits, unused in English).
; In: M/X 16-bit, DB $7E, X = record, Y = map offset ($D0D2,y top / $D112,y bottom), $28 = attribute.
; Out: Y advanced by 10 as the original loop leaves it.
; draft_name2 ($02:BF05, the picked player): same with X = record, map $D256,y / $D296,y and no attribute OR.
DRAFT_TILE = $0346
; draft_name3 ($02:BD4B, the lottery panel): map $D052,y / $D092,y, attribute $2000.
; One body per view: top/bottom map rows, attribute (ATTR_DP: OR the word at $28).
ATTR_DP = 1
.macro  draft_view top, bottom, attr, chr
        .local  put, orig, loop
        lda     a:$0002,x       ; a: = absolute: with D=0, dp,x would read bank 0 ($4000+ = I/O)
        and     #$FC00
        cmp     #$E000
        bne     orig
        txa
        xba
        and     #$00FF
        sec
        sbc     #$0040
        pha                     ; slot i (record $4000 + $100 i)
        lda     a:$0002,x
        plx
        pea     chr             ; BG3 chr base (VRAM word) of this screen
        jsr     draft_queue
        plx
    .if attr = ATTR_DP
        ora     $28
    .else
        ora     #attr
    .endif
        ldx     #5
put:    sta     top,y
        clc
        adc     #5
        sta     bottom,y
        sec
        sbc     #4
        iny
        iny
        dex
        bne     put
        rtl
orig:   lda     #5
        sta     $3E
loop:   lda     a:$0002,x
        clc
        adc     #$0200
    .if attr = ATTR_DP
        ora     $28
    .else
        ora     #attr
    .endif
        sta     top,y
        inc
        sta     bottom,y
        iny
        iny
        inx
        inx
        dec     $3E
        bne     loop
        rtl
.endmacro

draft_name:     draft_view $D0D2, $D112, ATTR_DP, $2000
draft_name2:    draft_view $D256, $D296, 0, $2000
draft_name3:    draft_view $D052, $D092, $2000, $3000

; draft_name4 ($02:C0D7, the signed-player result): name from the team roster, [$00],y (Y = player*32 + 2); map
; X (top) / X+$40 (bottom), attribute $2000; slot = map page & 7. Out: X advanced by 10 (Y is reloaded after).
draft_name4:
        lda     [$00],y
        and     #$FC00
        cmp     #$E000
        bne     @orig
        phx
        txa
        xba
        and     #$0007
        tax
        lda     [$00],y
        pea     $2000
        jsr     draft_queue
        plx
        plx
        ora     #$2000
        ldy     #5
@put:   sta     a:$0000,x
        clc
        adc     #5
        sta     a:$0040,x
        sec
        sbc     #4
        inx
        inx
        dey
        bne     @put
        rtl
@orig:  lda     #5
        sta     $3E
@loop:  lda     [$00],y
        clc
        adc     #$2200
        sta     a:$0000,x
        inc
        sta     a:$0040,x
        iny
        iny
        inx
        inx
        dec     $3E
        bne     @loop
        rtl

; Queue a tagged name's image. In: A = name word (k | ($E0 | n) << 8), X = slot, stack: return, chr base.
; Out: A = first tile (DRAFT_TILE + 10 * slot); X lost, Y kept.
draft_queue:
        pha                     ; 1,s name | 3,s return | 5,s chr base
        txa
        sta     $3E
        asl
        asl
        clc
        adc     $3E
        asl
        clc
        adc     #DRAFT_TILE
        pha                     ; 1,s first tile | 3,s name | 5,s return | 7,s chr base
        asl
        asl
        asl
        clc
        adc     7,s
        ldx     $0120
        sta     $0E00,x         ; VRAM word address: chr base + tile*8
        lda     #$0180
        sta     $0E02,x         ; VMAIN $80, DMAP $01
        lda     3,s
        and     #$00FF          ; k
        asl
        asl
        asl
        asl
        asl
        sta     $3E             ; k*32
        asl
        asl
        clc
        adc     $3E             ; k*160
        clc
        adc     #$8000
        sta     $3E             ; source address
        xba
        and     #$FF00
        ora     #$0018
        sta     $0E04,x         ; BBAD $18 ($2118), source low
        lda     $3E
        xba
        and     #$00FF
        sta     $0E06,x         ; source high (bank byte written next)
        lda     3,s
        xba
        and     #$0003
        clc
        adc     #$0020
        sep     #$20
        sta     $0E07,x         ; source bank $20 + n
        rep     #$20
        lda     #160
        sta     $0E08,x
        txa
        clc
        adc     #10
        sta     $0120
        pla
        sta     $3E
        pla                     ; drop the name word
        lda     $3E
        rts

; A = glyph g, X = map address of the glyph's top-left cell: 6 cells from X-4, top and bottom rows.
prof_put:
        pha
        txa
        sec
        sbc     #4
        tay
        pla
        asl
        asl
        asl
        asl
        asl
        ora     #4
        tax
@loop:  lda     f:PROF_DATA,x
        sta     $0000,y
        lda     f:PROF_DATA+16,x
        sta     $0040,y
        inx
        inx
        iny
        iny
        txa
        and     #$000F
        bne     @loop
        rts
