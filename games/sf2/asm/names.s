; Super Famista 2 English names. Placed at $23:8000 (file 0x118000).
; Each record's name bitmap (40x16, 10 tiles, filled by $02:ED7C) comes from a pre-rendered 160-byte image:
; bank $20 + n, $8000 + k*160, where the record's name bytes say byte2 = k (0-199), byte3 = $E0 | n.
; Records still holding kana codes (a name typed in by the player) or FFFF (kanji image) keep the original paths.
.p816
.smart +

IMG_BANK   = $20

.segment "CODE"
        jml     name_hook       ; $23:8000: from $02:ED86 (JML, not JSL)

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
