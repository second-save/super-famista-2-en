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
