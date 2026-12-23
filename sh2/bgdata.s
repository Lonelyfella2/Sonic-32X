! Background image data (mars_bg.py) and PWM samples (mars_pcm.py)
        .section .rodata
        .align  4
        .global _bg_pal
_bg_pal:
        .incbin "bg_pal.bin"
        .align  4
        .global _bg_segs
_bg_segs:
        .incbin "bg_segs.bin"
        .align  4
        .global _bg_map
_bg_map:
        .incbin "bg_map.bin"
        .global _bg_map_end
_bg_map_end:
        .align  4
        .global _pcm_data
_pcm_data:
        .incbin "pcm_data.bin"
        .align  4
