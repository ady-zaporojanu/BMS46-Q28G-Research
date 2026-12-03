; FUNCTION 000108c2 UNKNOWN_FUN_0108C2 BODY [[000108c2, 0001096d]]
; SYMBOL [USER_DEFINED Function] Global::UNKNOWN_FUN_0108C2
; PLATE: BMS46 catalog label; kind=function; confidence=HIGH_CONFIDENCE; source=BMS46_Q28G_functions_catalog
; XREF IN: DATA from 000105e2
000108C2  48 E7 00 30                                      movem.l {  A3 A2},-(SP)
000108C6  24 7C 00 FF 86 B4                                movea.l #0xff86b4,A2
000108CC  26 7C 00 FF 82 54                                movea.l #0xff8254,A3
; XREF OUT: READ_WRITE to 00ff98fd
000108D2  00 39 00 04 00 FF 98 FD                          ori.b #0x4,(0x00ff98fd).l
; XREF OUT: READ to 00ff84a2
000108DA  4A 39 00 FF 84 A2                                tst.b (0x00ff84a2).l
; XREF OUT: CONDITIONAL_JUMP to 000108ea
000108E0  66 08                                            bne.b 0x000108ea
; XREF OUT: READ to 00ff8254
000108E2  0C 53 FF FF                                      cmpi.w #-0x1,(A3)
; XREF OUT: CONDITIONAL_JUMP to 000108ea
000108E6  64 02                                            bcc.b 0x000108ea
; XREF OUT: READ_WRITE to 00ff8254
000108E8  52 53                                            addq.w #0x1,(A3)
; SYMBOL [DEFAULT Label] Global::LAB_000108ea
; XREF IN: CONDITIONAL_JUMP from 000108e0 | CONDITIONAL_JUMP from 000108e6
; XREF OUT: UNCONDITIONAL_CALL to 0001c6a8
000108EA  4E B9 00 01 C6 A8                                jsr 0x0001c6a8.l
; XREF OUT: UNCONDITIONAL_CALL to 0001d552
000108F0  4E B9 00 01 D5 52                                jsr 0x0001d552.l
; XREF OUT: UNCONDITIONAL_CALL to 0001e2e4
000108F6  4E B9 00 01 E2 E4                                jsr 0x0001e2e4.l
; XREF OUT: UNCONDITIONAL_CALL to 0001f340
000108FC  4E B9 00 01 F3 40                                jsr 0x0001f340.l
; XREF OUT: UNCONDITIONAL_CALL to 0001c80a
00010902  4E B9 00 01 C8 0A                                jsr 0x0001c80a.l
; XREF OUT: UNCONDITIONAL_CALL to 00021068
00010908  4E B9 00 02 10 68                                jsr 0x00021068.l
; XREF OUT: UNCONDITIONAL_CALL to 00016452
0001090E  4E B9 00 01 64 52                                jsr 0x00016452.l
; XREF OUT: READ to 00ff9804
00010914  08 39 00 00 00 FF 98 04                          btst.b 0x0,(0x00ff9804).l
; XREF OUT: CONDITIONAL_JUMP to 00010924
0001091C  67 06                                            beq.b 0x00010924
; XREF OUT: UNCONDITIONAL_CALL to 0001c276
0001091E  4E B9 00 01 C2 76                                jsr 0x0001c276.l
; SYMBOL [DEFAULT Label] Global::LAB_00010924
; XREF IN: CONDITIONAL_JUMP from 0001091c
; XREF OUT: UNCONDITIONAL_CALL to 00023ef2
00010924  4E B9 00 02 3E F2                                jsr 0x00023ef2.l
; XREF OUT: READ to 00ff8683
0001092A  08 39 00 02 00 FF 86 83                          btst.b 0x2,(0x00ff8683).l
; XREF OUT: CONDITIONAL_JUMP to 00010940
00010932  67 0C                                            beq.b 0x00010940
; XREF OUT: READ to 00ff86b4
00010934  0C 12 00 01                                      cmpi.b #0x1,(A2)
; XREF OUT: CONDITIONAL_JUMP to 00010946
00010938  67 0C                                            beq.b 0x00010946
; XREF OUT: READ to 00ff86b4
0001093A  0C 12 00 02                                      cmpi.b #0x2,(A2)
; XREF OUT: CONDITIONAL_JUMP to 00010946
0001093E  67 06                                            beq.b 0x00010946
; SYMBOL [DEFAULT Label] Global::LAB_00010940
; XREF IN: CONDITIONAL_JUMP from 00010932
; XREF OUT: UNCONDITIONAL_CALL to 00028e08
00010940  4E B9 00 02 8E 08                                jsr 0x00028e08.l
; SYMBOL [DEFAULT Label] Global::LAB_00010946
; XREF IN: CONDITIONAL_JUMP from 00010938 | CONDITIONAL_JUMP from 0001093e
; XREF OUT: UNCONDITIONAL_CALL to 000289d2
00010946  4E B9 00 02 89 D2                                jsr 0x000289d2.l
; XREF OUT: UNCONDITIONAL_CALL to 0002c938
0001094C  4E B9 00 02 C9 38                                jsr 0x0002c938.l
; XREF OUT: READ to 00ff85eb
00010952  08 39 00 07 00 FF 85 EB                          btst.b 0x7,(0x00ff85eb).l
; XREF OUT: CONDITIONAL_JUMP to 00010962
0001095A  66 06                                            bne.b 0x00010962
; XREF OUT: UNCONDITIONAL_CALL to 0002b45a
0001095C  4E B9 00 02 B4 5A                                jsr 0x0002b45a.l
; SYMBOL [DEFAULT Label] Global::LAB_00010962
; XREF IN: CONDITIONAL_JUMP from 0001095a
; XREF OUT: UNCONDITIONAL_CALL to 0002c336
00010962  4E B9 00 02 C3 36                                jsr 0x0002c336.l
; XREF OUT: READ to Stack[-0x8]
00010968  4C DF 0C 00                                      movem.l (SP)+,{  A2 A3}
0001096C  4E 75                                            rts
; END FUNCTION BODY RANGE 000108c2 UNKNOWN_FUN_0108C2

; FUNCTION 00010b6e UNKNOWN_FUN_010B6E BODY [[00010b6e, 00010c25]]
; SYMBOL [USER_DEFINED Function] Global::UNKNOWN_FUN_010B6E
; PLATE: BMS46 catalog label; kind=function; confidence=HIGH_CONFIDENCE; source=BMS46_Q28G_functions_catalog
; XREF IN: DATA from 0001060a | DATA from 0001063c
; XREF OUT: DATA to Stack[-0x4]
00010B6E  2F 0A                                            move.l A2,-(SP)
00010B70  24 7C 00 FF 88 CB                                movea.l #0xff88cb,A2
; XREF OUT: READ_WRITE to 00ff98fd
00010B76  00 39 00 10 00 FF 98 FD                          ori.b #0x10,(0x00ff98fd).l
; XREF OUT: UNCONDITIONAL_CALL to 0001a6ca
00010B7E  4E B9 00 01 A6 CA                                jsr 0x0001a6ca.l
; XREF OUT: UNCONDITIONAL_CALL to 0001a44a
00010B84  4E B9 00 01 A4 4A                                jsr 0x0001a44a.l
; XREF OUT: UNCONDITIONAL_CALL to 0001cfe8
00010B8A  4E B9 00 01 CF E8                                jsr 0x0001cfe8.l
; XREF OUT: UNCONDITIONAL_CALL to 00022616
00010B90  4E B9 00 02 26 16                                jsr 0x00022616.l
; XREF OUT: UNCONDITIONAL_CALL to 00015d88
00010B96  4E B9 00 01 5D 88                                jsr 0x00015d88.l
; XREF OUT: UNCONDITIONAL_CALL to 0001cc7e
00010B9C  4E B9 00 01 CC 7E                                jsr 0x0001cc7e.l
; XREF OUT: UNCONDITIONAL_CALL to 00021114
00010BA2  4E B9 00 02 11 14                                jsr 0x00021114.l
; XREF OUT: UNCONDITIONAL_CALL to 00020e54
00010BA8  4E B9 00 02 0E 54                                jsr 0x00020e54.l
; XREF OUT: UNCONDITIONAL_CALL to 00020a90
00010BAE  4E B9 00 02 0A 90                                jsr 0x00020a90.l
; XREF OUT: UNCONDITIONAL_CALL to 000206da
00010BB4  4E B9 00 02 06 DA                                jsr 0x000206da.l
; XREF OUT: UNCONDITIONAL_CALL to 00020cc6
00010BBA  4E B9 00 02 0C C6                                jsr 0x00020cc6.l
; XREF OUT: UNCONDITIONAL_CALL to 0002414a
00010BC0  4E B9 00 02 41 4A                                jsr 0x0002414a.l
; XREF OUT: UNCONDITIONAL_CALL to 0002a470
00010BC6  4E B9 00 02 A4 70                                jsr 0x0002a470.l
; XREF OUT: READ to 00ff8ab5
00010BCC  4A 39 00 FF 8A B5                                tst.b (0x00ff8ab5).l
; XREF OUT: CONDITIONAL_JUMP to 00010be4
00010BD2  67 10                                            beq.b 0x00010be4
; XREF OUT: READ to 00ff8ad0
00010BD4  10 39 00 FF 8A D0                                move.b (0x00ff8ad0).l,D0b
; XREF OUT: DATA to Stack[-0x8]
00010BDA  2F 00                                            move.l D0,-(SP)
; XREF OUT: UNCONDITIONAL_CALL to 00032fca
00010BDC  4E B9 00 03 2F CA                                jsr 0x00032fca.l
00010BE2  58 8F                                            addq.l #0x4,SP
; SYMBOL [DEFAULT Label] Global::LAB_00010be4
; XREF IN: CONDITIONAL_JUMP from 00010bd2
; XREF OUT: READ to 00ff88cb
00010BE4  0C 12 00 FF                                      cmpi.b #-0x1,(A2)
; XREF OUT: CONDITIONAL_JUMP to 00010bec
00010BE8  64 02                                            bcc.b 0x00010bec
; XREF OUT: READ_WRITE to 00ff88cb
00010BEA  52 12                                            addq.b #0x1,(A2)
; SYMBOL [DEFAULT Label] Global::LAB_00010bec
; XREF IN: CONDITIONAL_JUMP from 00010be8
; XREF OUT: UNCONDITIONAL_CALL to 00017314
00010BEC  4E B9 00 01 73 14                                jsr 0x00017314.l
; XREF OUT: UNCONDITIONAL_CALL to 0002034e
00010BF2  4E B9 00 02 03 4E                                jsr 0x0002034e.l
; XREF OUT: UNCONDITIONAL_CALL to 0001c346
00010BF8  4E B9 00 01 C3 46                                jsr 0x0001c346.l
; XREF OUT: UNCONDITIONAL_CALL to 0002093c
00010BFE  4E B9 00 02 09 3C                                jsr 0x0002093c.l
; XREF OUT: UNCONDITIONAL_CALL to 0002087c
00010C04  4E B9 00 02 08 7C                                jsr 0x0002087c.l
; XREF OUT: UNCONDITIONAL_CALL to 000233fc
00010C0A  4E B9 00 02 33 FC                                jsr 0x000233fc.l
; XREF OUT: UNCONDITIONAL_CALL to 0001bdcc
00010C10  4E B9 00 01 BD CC                                jsr 0x0001bdcc.l
; XREF OUT: UNCONDITIONAL_CALL to 0001ad52
00010C16  4E B9 00 01 AD 52                                jsr 0x0001ad52.l
; XREF OUT: UNCONDITIONAL_CALL to 0001b09c
00010C1C  4E B9 00 01 B0 9C                                jsr 0x0001b09c.l
00010C22  24 5F                                            movea.l (SP)+,A2
00010C24  4E 75                                            rts
; END FUNCTION BODY RANGE 00010b6e UNKNOWN_FUN_010B6E

; FUNCTION 00017314 set_Engine_Timing_Advance BODY [[00017314, 00017499]]
; SYMBOL [USER_DEFINED Function] Global::set_Engine_Timing_Advance
; PLATE: BMS46 catalog label; kind=function; confidence=CONFIRMED; source=BMS46_Q28G_functions_catalog
; XREF IN: UNCONDITIONAL_CALL from 00010bec
00017314  48 E7 3F 3C                                      movem.l {  A5 A4 A3 A2 D7 D6 D5 D4 D3 D2},-(SP)
00017318  2A 7C 00 FF 84 18                                movea.l #0xff8418,A5
0001731E  42 43                                            clr.w D3w
; XREF OUT: READ to 00ff8594
00017320  08 39 00 07 00 FF 85 94                          btst.b 0x7,(0x00ff8594).l
; XREF OUT: CONDITIONAL_JUMP to 00017332
00017328  67 08                                            beq.b 0x00017332
; XREF OUT: READ to 0000a9ae
0001732A  1A 39 00 00 A9 AE                                move.b (0x0000a9ae).l,D5b
; XREF OUT: UNCONDITIONAL_JUMP to 00017338
00017330  60 06                                            bra.b 0x00017338
; SYMBOL [DEFAULT Label] Global::LAB_00017332
; XREF IN: CONDITIONAL_JUMP from 00017328
; XREF OUT: READ to 0000a48d
00017332  1A 39 00 00 A4 8D                                move.b (0x0000a48d).l,D5b
; SYMBOL [DEFAULT Label] Global::LAB_00017338
; XREF IN: UNCONDITIONAL_JUMP from 00017330
00017338  7C 00                                            moveq #0x0,D6
; XREF OUT: READ to 00ff8419
0001733A  1C 39 00 FF 84 19                                move.b (0x00ff8419).l,D6b
00017340  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff8478
00017342  10 39 00 FF 84 78                                move.b (0x00ff8478).l,D0b
00017348  DC 80                                            add.l D0,D6
0001734A  70 1E                                            moveq #0x1e,D0
0001734C  9C 80                                            sub.l D0,D6
0001734E  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff8489
00017350  10 39 00 FF 84 89                                move.b (0x00ff8489).l,D0b
00017356  DC 80                                            add.l D0,D6
00017358  70 1E                                            moveq #0x1e,D0
0001735A  9C 80                                            sub.l D0,D6
0001735C  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff84f0
0001735E  10 39 00 FF 84 F0                                move.b (0x00ff84f0).l,D0b
00017364  9C 80                                            sub.l D0,D6
00017366  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff840c
00017368  10 39 00 FF 84 0C                                move.b (0x00ff840c).l,D0b
0001736E  9C 80                                            sub.l D0,D6
00017370  0C 86 00 00 00 FF                                cmpi.l #0xff,D6
; XREF OUT: CONDITIONAL_JUMP to 0001737e
00017376  6F 06                                            ble.b 0x0001737e
00017378  2C 3C 00 00 00 FF                                move.l #0xff,D6
; SYMBOL [DEFAULT Label] Global::LAB_0001737e
; XREF IN: CONDITIONAL_JUMP from 00017376
0001737E  4A 86                                            tst.l D6
; XREF OUT: CONDITIONAL_JUMP to 00017384
00017380  6C 02                                            bge.b 0x00017384
00017382  7C 00                                            moveq #0x0,D6
; SYMBOL [DEFAULT Label] Global::LAB_00017384
; XREF IN: CONDITIONAL_JUMP from 00017380
; XREF OUT: READ to 00ff840d
00017384  08 39 00 07 00 FF 84 0D                          btst.b 0x7,(0x00ff840d).l
; XREF OUT: CONDITIONAL_JUMP to 00017398
0001738C  67 0A                                            beq.b 0x00017398
; XREF OUT: WRITE to 00ff8418
0001738E  1A 86                                            move.b D6b,(A5)
; XREF OUT: READ_WRITE to 00ff840d
00017390  02 39 00 7F 00 FF 84 0D                          andi.b #0x7f,(0x00ff840d).l
; SYMBOL [DEFAULT Label] Global::LAB_00017398
; XREF IN: CONDITIONAL_JUMP from 0001738c
; XREF OUT: READ to 000085c9
00017398  4A 39 00 00 85 C9                                tst.b (0x000085c9).l
; XREF OUT: CONDITIONAL_JUMP to 000173b8
0001739E  67 18                                            beq.b 0x000173b8
; XREF OUT: READ to 00ff84e5
000173A0  08 39 00 00 00 FF 84 E5                          btst.b 0x0,(0x00ff84e5).l
; XREF OUT: CONDITIONAL_JUMP to 000173b8
000173A8  67 0E                                            beq.b 0x000173b8
; XREF OUT: READ to 00ff84f2 | WRITE to 00ff8418
000173AA  1A B9 00 FF 84 F2                                move.b (0x00ff84f2).l,(A5)
; XREF OUT: READ_WRITE to 00ff84e5
000173B0  02 39 00 FE 00 FF 84 E5                          andi.b #-0x2,(0x00ff84e5).l
; SYMBOL [DEFAULT Label] Global::LAB_000173b8
; XREF IN: CONDITIONAL_JUMP from 0001739e | CONDITIONAL_JUMP from 000173a8
; XREF OUT: WRITE to 00ff841e
000173B8  13 C6 00 FF 84 1E                                move.b D6b,(0x00ff841e).l
; XREF OUT: READ to 00ff84a2
000173BE  4A 39 00 FF 84 A2                                tst.b (0x00ff84a2).l
; XREF OUT: CONDITIONAL_JUMP to 000173ce
000173C4  66 08                                            bne.b 0x000173ce
; XREF OUT: UNCONDITIONAL_CALL to 00015e00
000173C6  4E B9 00 01 5E 00                                jsr 0x00015e00.l
; XREF OUT: UNCONDITIONAL_JUMP to 000173d4
000173CC  60 06                                            bra.b 0x000173d4
; SYMBOL [DEFAULT Label] Global::LAB_000173ce
; XREF IN: CONDITIONAL_JUMP from 000173c4
; XREF OUT: READ to 00ff841e | WRITE to 00ff8418
000173CE  1A B9 00 FF 84 1E                                move.b (0x00ff841e).l,(A5)
; SYMBOL [DEFAULT Label] Global::LAB_000173d4
; XREF IN: UNCONDITIONAL_JUMP from 000173cc
000173D4  7C 00                                            moveq #0x0,D6
; XREF OUT: READ to 00ff8418
000173D6  1C 15                                            move.b (A5),D6b
000173D8  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff8464
000173DA  10 39 00 FF 84 64                                move.b (0x00ff8464).l,D0b
000173E0  DC 80                                            add.l D0,D6
000173E2  70 1E                                            moveq #0x1e,D0
000173E4  9C 80                                            sub.l D0,D6
000173E6  78 03                                            moveq #0x3,D4
; XREF OUT: READ to 00ff83c0
000173E8  1E 39 00 FF 83 C0                                move.b (0x00ff83c0).l,D7b
000173EE  02 87 00 00 00 80                                andi.l #0x80,D7
000173F4  28 7C 00 FF 84 75                                movea.l #0xff8475,A4
000173FA  26 7C 00 00 A9 AD                                movea.l #0xa9ad,A3
00017400  24 7C 00 FF 83 D7                                movea.l #0xff83d7,A2
; SYMBOL [DEFAULT Label] Global::LAB_00017406
; XREF IN: CONDITIONAL_JUMP from 00017478
00017406  24 06                                            move.l D6,D2
00017408  4A 87                                            tst.l D7
; XREF OUT: CONDITIONAL_JUMP to 00017416
0001740A  67 0A                                            beq.b 0x00017416
0001740C  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff83c8
0001740E  10 39 00 FF 83 C8                                move.b (0x00ff83c8).l,D0b
; XREF OUT: UNCONDITIONAL_JUMP to 0001741a
00017414  60 04                                            bra.b 0x0001741a
; SYMBOL [DEFAULT Label] Global::LAB_00017416
; XREF IN: CONDITIONAL_JUMP from 0001740a
00017416  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff83d6
00017418  10 12                                            move.b (A2),D0b
; SYMBOL [DEFAULT Label] Global::LAB_0001741a
; XREF IN: UNCONDITIONAL_JUMP from 00017414
0001741A  94 80                                            sub.l D0,D2
0001741C  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff85ae
0001741E  10 39 00 FF 85 AE                                move.b (0x00ff85ae).l,D0b
00017424  B4 80                                            cmp.l D0,D2
; XREF OUT: CONDITIONAL_JUMP to 0001743a
00017426  6F 12                                            ble.b 0x0001743a
; XREF OUT: READ to 00ff8594
00017428  08 39 00 07 00 FF 85 94                          btst.b 0x7,(0x00ff8594).l
; XREF OUT: CONDITIONAL_JUMP to 0001743a
00017430  67 08                                            beq.b 0x0001743a
00017432  74 00                                            moveq #0x0,D2
; XREF OUT: READ to 00ff85ae
00017434  14 39 00 FF 85 AE                                move.b (0x00ff85ae).l,D2b
; SYMBOL [DEFAULT Label] Global::LAB_0001743a
; XREF IN: CONDITIONAL_JUMP from 00017426 | CONDITIONAL_JUMP from 00017430
0001743A  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 0000a9ad | READ to 0000a9ac
0001743C  10 13                                            move.b (A3),D0b
0001743E  D4 80                                            add.l D0,D2
00017440  04 82 00 00 00 80                                subi.l #0x80,D2
00017446  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 0000a48c
00017448  10 39 00 00 A4 8C                                move.b (0x0000a48c).l,D0b
0001744E  B4 80                                            cmp.l D0,D2
; XREF OUT: CONDITIONAL_JUMP to 0001745a
00017450  6F 08                                            ble.b 0x0001745a
00017452  74 00                                            moveq #0x0,D2
; XREF OUT: READ to 0000a48c
00017454  14 39 00 00 A4 8C                                move.b (0x0000a48c).l,D2b
; SYMBOL [DEFAULT Label] Global::LAB_0001745a
; XREF IN: CONDITIONAL_JUMP from 00017450
0001745A  70 00                                            moveq #0x0,D0
0001745C  10 05                                            move.b D5b,D0b
0001745E  B4 80                                            cmp.l D0,D2
; XREF OUT: CONDITIONAL_JUMP to 00017466
00017460  6C 04                                            bge.b 0x00017466
00017462  74 00                                            moveq #0x0,D2
00017464  14 05                                            move.b D5b,D2b
; SYMBOL [DEFAULT Label] Global::LAB_00017466
; XREF IN: CONDITIONAL_JUMP from 00017460
; XREF OUT: WRITE to 00ff8475 | WRITE to 00ff8474
00017466  18 82                                            move.b D2b,(A4)
00017468  70 00                                            moveq #0x0,D0
0001746A  10 02                                            move.b D2b,D0b
0001746C  D6 40                                            add.w D0w,D3w
0001746E  53 8A                                            subq.l #0x1,A2
00017470  53 8B                                            subq.l #0x1,A3
00017472  53 8C                                            subq.l #0x1,A4
00017474  53 04                                            subq.b #0x1,D4b
00017476  4A 04                                            tst.b D4b
; XREF OUT: CONDITIONAL_JUMP to 00017406
00017478  6C 8C                                            bge.b 0x00017406
0001747A  70 00                                            moveq #0x0,D0
0001747C  30 03                                            move.w D3w,D0w
0001747E  E4 80                                            asr.l #0x2,D0
; XREF OUT: WRITE to 00ff8476
00017480  13 C0 00 FF 84 76                                move.b D0b,(0x00ff8476).l
; XREF OUT: DATA to 00ff8472
00017486  48 79 00 FF 84 72                                pea (0xff8472).l
; XREF OUT: UNCONDITIONAL_CALL to 000194cc
0001748C  4E B9 00 01 94 CC                                jsr 0x000194cc.l
00017492  58 8F                                            addq.l #0x4,SP
; XREF OUT: READ to Stack[-0x28]
00017494  4C DF 3C FC                                      movem.l (SP)+,{  D2 D3 D4 D5 D6 D7 A2 A3 A4 A5}
00017498  4E 75                                            rts
; END FUNCTION BODY RANGE 00017314 set_Engine_Timing_Advance

; FUNCTION 000194cc UNKNOWN_FUN_0194CC BODY [[000194cc, 00019599]]
; SYMBOL [USER_DEFINED Function] Global::UNKNOWN_FUN_0194CC
; PLATE: BMS46 catalog label; kind=function; confidence=HIGH_CONFIDENCE; source=BMS46_Q28G_functions_catalog
; XREF IN: UNCONDITIONAL_CALL from 0001748c
000194CC  48 E7 30 38                                      movem.l {  A4 A3 A2 D3 D2},-(SP)
; XREF OUT: READ to Stack[0x4]
000194D0  22 6F 00 18                                      movea.l (0x18,SP),A1
000194D4  72 02                                            moveq #0x2,D1
000194D6  24 7C 00 FF FF 20                                movea.l #0xffff20,A2
000194DC  26 7C 00 01 4B 32                                movea.l #0x14b32,A3
000194E2  28 7C 00 FF 82 76                                movea.l #0xff8276,A4
; SYMBOL [DEFAULT Label] Global::LAB_000194e8
; XREF IN: CONDITIONAL_JUMP from 00019590
; XREF OUT: READ to 00014b32 | READ to 00014b33
000194E8  16 1B                                            move.b (A3)+,D3b
000194EA  70 00                                            moveq #0x0,D0
000194EC  10 03                                            move.b D3b,D0b
000194EE  14 31 08 00                                      move.b (0x0,A1,D0*0x1),D2b
000194F2  02 82 00 00 00 FF                                andi.l #0xff,D2
000194F8  EB 8A                                            lsl.l #0x5,D2
000194FA  04 82 00 00 03 C0                                subi.l #0x3c0,D2
; XREF OUT: READ to 00ff8276
00019500  30 14                                            move.w (A4),D0w
00019502  02 40 00 01                                      andi.w #0x1,D0w
; XREF OUT: CONDITIONAL_JUMP to 00019546
00019506  66 3E                                            bne.b 0x00019546
00019508  70 00                                            moveq #0x0,D0
0001950A  10 03                                            move.b D3b,D0b
0001950C  20 7C 00 01 4B 42                                movea.l #0x14b42,A0
; XREF OUT: READ to 00014b48 | READ to 00014b46
00019512  30 30 02 00                                      move.w (0x0,A0,D0w*0x2),D0w
00019516  02 80 00 00 FF FF                                andi.l #0xffff,D0
0001951C  90 82                                            sub.l D2,D0
0001951E  24 00                                            move.l D0,D2
00019520  26 3C 00 00 78 00                                move.l #0x7800,D3
; XREF OUT: UNCONDITIONAL_JUMP to 0001952e
00019526  60 06                                            bra.b 0x0001952e
; SYMBOL [DEFAULT Label] Global::LAB_00019528
; XREF IN: CONDITIONAL_JUMP from 00019530
00019528  04 82 00 00 78 00                                subi.l #0x7800,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001952e
; XREF IN: UNCONDITIONAL_JUMP from 00019526
0001952E  B4 83                                            cmp.l D3,D2
; XREF OUT: CONDITIONAL_JUMP to 00019528
00019530  6C F6                                            bge.b 0x00019528
; XREF OUT: UNCONDITIONAL_JUMP to 0001953a
00019532  60 06                                            bra.b 0x0001953a
; SYMBOL [DEFAULT Label] Global::LAB_00019534
; XREF IN: CONDITIONAL_JUMP from 0001953c
00019534  06 82 00 00 78 00                                addi.l #0x7800,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001953a
; XREF IN: UNCONDITIONAL_JUMP from 00019532
0001953A  4A 82                                            tst.l D2
; XREF OUT: CONDITIONAL_JUMP to 00019534
0001953C  6D F6                                            blt.b 0x00019534
; XREF OUT: WRITE to 00ffff2a | DATA to 0000781a
0001953E  35 7C 78 1A 00 0A                                move.w #0x781a,(0xa,A2)
; XREF OUT: UNCONDITIONAL_JUMP to 00019582
00019544  60 3C                                            bra.b 0x00019582
; SYMBOL [DEFAULT Label] Global::LAB_00019546
; XREF IN: CONDITIONAL_JUMP from 00019506
00019546  70 00                                            moveq #0x0,D0
00019548  10 03                                            move.b D3b,D0b
0001954A  20 7C 00 01 4B 3A                                movea.l #0x14b3a,A0
; XREF OUT: READ to 00014b3e
00019550  30 30 02 00                                      move.w (0x0,A0,D0w*0x2),D0w
00019554  02 80 00 00 FF FF                                andi.l #0xffff,D0
0001955A  90 82                                            sub.l D2,D0
0001955C  24 00                                            move.l D0,D2
0001955E  26 3C 00 00 3C 00                                move.l #0x3c00,D3
; XREF OUT: UNCONDITIONAL_JUMP to 0001956c
00019564  60 06                                            bra.b 0x0001956c
; SYMBOL [DEFAULT Label] Global::LAB_00019566
; XREF IN: CONDITIONAL_JUMP from 0001956e
00019566  04 82 00 00 3C 00                                subi.l #0x3c00,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001956c
; XREF IN: UNCONDITIONAL_JUMP from 00019564
0001956C  B4 83                                            cmp.l D3,D2
; XREF OUT: CONDITIONAL_JUMP to 00019566
0001956E  6C F6                                            bge.b 0x00019566
; XREF OUT: UNCONDITIONAL_JUMP to 00019578
00019570  60 06                                            bra.b 0x00019578
; SYMBOL [DEFAULT Label] Global::LAB_00019572
; XREF IN: CONDITIONAL_JUMP from 0001957a
00019572  06 82 00 00 3C 00                                addi.l #0x3c00,D2
; SYMBOL [DEFAULT Label] Global::LAB_00019578
; XREF IN: UNCONDITIONAL_JUMP from 00019570
00019578  4A 82                                            tst.l D2
; XREF OUT: CONDITIONAL_JUMP to 00019572
0001957A  6D F6                                            blt.b 0x00019572
; XREF OUT: WRITE to 00ffff3a | DATA to 00003c18
0001957C  35 7C 3C 18 00 0A                                move.w #0x3c18,(0xa,A2)
; SYMBOL [DEFAULT Label] Global::LAB_00019582
; XREF IN: UNCONDITIONAL_JUMP from 00019544
; XREF OUT: WRITE to 00ffff24 | WRITE to 00ffff34
00019582  35 42 00 04                                      move.w D2w,(0x4,A2)
00019586  70 10                                            moveq #0x10,D0
00019588  D5 C0                                            adda.l D0,A2
0001958A  52 01                                            addq.b #0x1,D1b
0001958C  0C 01 00 05                                      cmpi.b #0x5,D1b
; XREF OUT: CONDITIONAL_JUMP to 000194e8
00019590  63 00 FF 56                                      bls.w 0x000194e8
; XREF OUT: READ to Stack[-0x14]
00019594  4C DF 1C 0C                                      movem.l (SP)+,{  D2 D3 A2 A3 A4}
00019598  4E 75                                            rts
; END FUNCTION BODY RANGE 000194cc UNKNOWN_FUN_0194CC

; FUNCTION 0002034e PROVISIONAL_CAL_CONSUMER_02034E BODY [[0002034e, 00020471]]
; SYMBOL [USER_DEFINED Function] Global::PROVISIONAL_CAL_CONSUMER_02034E
; PLATE: BMS46 catalog label; kind=function; confidence=CONFIRMED; source=BMS46_Q28G_functions_catalog
; XREF IN: UNCONDITIONAL_CALL from 00010bf2
0002034E  48 E7 3E 30                                      movem.l {  A3 A2 D6 D5 D4 D3 D2},-(SP)
00020352  22 7C 00 FF 83 E9                                movea.l #0xff83e9,A1
00020358  20 7C 00 FF 84 F6                                movea.l #0xff84f6,A0
0002035E  42 04                                            clr.b D4b
; XREF OUT: READ to 00ff8594
00020360  08 39 00 07 00 FF 85 94                          btst.b 0x7,(0x00ff8594).l
; XREF OUT: CONDITIONAL_JUMP to 0002037c
00020368  67 12                                            beq.b 0x0002037c
0002036A  72 00                                            moveq #0x0,D1
; XREF OUT: READ to 00009e00
0002036C  12 39 00 00 9E 00                                move.b (0x00009e00).l,D1b
00020372  E1 49                                            lsl.w #0x8,D1w
; XREF OUT: READ to 00009e02
00020374  1C 39 00 00 9E 02                                move.b (0x00009e02).l,D6b
; XREF OUT: UNCONDITIONAL_JUMP to 0002038c
0002037A  60 10                                            bra.b 0x0002038c
; SYMBOL [DEFAULT Label] Global::LAB_0002037c
; XREF IN: CONDITIONAL_JUMP from 00020368
0002037C  72 00                                            moveq #0x0,D1
; XREF OUT: READ to 00009dff
0002037E  12 39 00 00 9D FF                                move.b (0x00009dff).l,D1b
00020384  E1 49                                            lsl.w #0x8,D1w
; XREF OUT: READ to 00009e01
00020386  1C 39 00 00 9E 01                                move.b (0x00009e01).l,D6b
; SYMBOL [DEFAULT Label] Global::LAB_0002038c
; XREF IN: UNCONDITIONAL_JUMP from 0002037a
; XREF OUT: READ to 00ff8498
0002038C  08 39 00 02 00 FF 84 98                          btst.b 0x2,(0x00ff8498).l
; XREF OUT: CONDITIONAL_JUMP to 000203ac
00020394  67 16                                            beq.b 0x000203ac
; XREF OUT: READ to 00ff8334
00020396  10 39 00 FF 83 34                                move.b (0x00ff8334).l,D0b
; XREF OUT: READ to 0000917f
0002039C  B0 39 00 00 91 7F                                cmp.b (0x0000917f).l,D0b
; XREF OUT: CONDITIONAL_JUMP to 000203ac
000203A2  63 08                                            bls.b 0x000203ac
; XREF OUT: READ to 00ff83b5
000203A4  1A 39 00 FF 83 B5                                move.b (0x00ff83b5).l,D5b
; XREF OUT: UNCONDITIONAL_JUMP to 000203b2
000203AA  60 06                                            bra.b 0x000203b2
; SYMBOL [DEFAULT Label] Global::LAB_000203ac
; XREF IN: CONDITIONAL_JUMP from 00020394 | CONDITIONAL_JUMP from 000203a2
; XREF OUT: READ to 00ff83b7
000203AC  1A 39 00 FF 83 B7                                move.b (0x00ff83b7).l,D5b
; SYMBOL [DEFAULT Label] Global::LAB_000203b2
; XREF IN: UNCONDITIONAL_JUMP from 000203aa
000203B2  76 03                                            moveq #0x3,D3
000203B4  24 7C 00 FF 83 C7                                movea.l #0xff83c7,A2
000203BA  26 7C 00 FF 84 75                                movea.l #0xff8475,A3
; SYMBOL [DEFAULT Label] Global::LAB_000203c0
; XREF IN: CONDITIONAL_JUMP from 0002044a
000203C0  74 00                                            moveq #0x0,D2
; XREF OUT: READ to 00ff8475 | READ to 00ff8474
000203C2  14 13                                            move.b (A3),D2b
000203C4  70 00                                            moveq #0x0,D0
000203C6  10 05                                            move.b D5b,D0b
000203C8  B4 80                                            cmp.l D0,D2
; XREF OUT: CONDITIONAL_JUMP to 000203d6
000203CA  64 0A                                            bcc.b 0x000203d6
000203CC  70 00                                            moveq #0x0,D0
000203CE  10 05                                            move.b D5b,D0b
000203D0  90 82                                            sub.l D2,D0
000203D2  24 00                                            move.l D0,D2
; XREF OUT: UNCONDITIONAL_JUMP to 000203d8
000203D4  60 02                                            bra.b 0x000203d8
; SYMBOL [DEFAULT Label] Global::LAB_000203d6
; XREF IN: CONDITIONAL_JUMP from 000203ca
000203D6  74 00                                            moveq #0x0,D2
; SYMBOL [DEFAULT Label] Global::LAB_000203d8
; XREF IN: UNCONDITIONAL_JUMP from 000203d4
000203D8  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff83b6
000203DA  10 39 00 FF 83 B6                                move.b (0x00ff83b6).l,D0b
000203E0  4C 02 00 00                                      mulu.l D2,D0
000203E4  EC 88                                            lsr.l #0x6,D0
000203E6  24 00                                            move.l D0,D2
; XREF OUT: CONDITIONAL_JUMP to 0002041e
000203E8  67 34                                            beq.b 0x0002041e
000203EA  70 01                                            moveq #0x1,D0
000203EC  E7 28                                            lsl.b D3,D0b
; XREF OUT: READ_WRITE to 00ff83e9
000203EE  81 11                                            or.b D0b,(A1)
; XREF OUT: READ to 00ff84e5
000203F0  08 39 00 06 00 FF 84 E5                          btst.b 0x6,(0x00ff84e5).l
; XREF OUT: CONDITIONAL_JUMP to 0002041a
000203F8  66 20                                            bne.b 0x0002041a
; XREF OUT: READ to 00ff97ee
000203FA  B2 79 00 FF 97 EE                                cmp.w (0x00ff97ee).l,D1w
; XREF OUT: CONDITIONAL_JUMP to 0002041a
00020400  64 18                                            bcc.b 0x0002041a
; XREF OUT: READ to 00ff8334
00020402  BC 39 00 FF 83 34                                cmp.b (0x00ff8334).l,D6b
; XREF OUT: CONDITIONAL_JUMP to 0002041a
00020408  64 10                                            bcc.b 0x0002041a
; XREF OUT: READ to 00ff83e8
0002040A  4A 39 00 FF 83 E8                                tst.b (0x00ff83e8).l
; XREF OUT: CONDITIONAL_JUMP to 0002041a
00020410  66 08                                            bne.b 0x0002041a
00020412  70 01                                            moveq #0x1,D0
00020414  E7 28                                            lsl.b D3,D0b
00020416  88 00                                            or.b D0b,D4b
; XREF OUT: UNCONDITIONAL_JUMP to 00020426
00020418  60 0C                                            bra.b 0x00020426
; SYMBOL [DEFAULT Label] Global::LAB_0002041a
; XREF IN: CONDITIONAL_JUMP from 000203f8 | CONDITIONAL_JUMP from 00020400 | CONDITIONAL_JUMP from 00020408 | CONDITIONAL_JUMP from 00020410
0002041A  74 00                                            moveq #0x0,D2
; XREF OUT: UNCONDITIONAL_JUMP to 00020426
0002041C  60 08                                            bra.b 0x00020426
; SYMBOL [DEFAULT Label] Global::LAB_0002041e
; XREF IN: CONDITIONAL_JUMP from 000203e8
0002041E  70 01                                            moveq #0x1,D0
00020420  E7 28                                            lsl.b D3,D0b
00020422  46 00                                            not.b D0b
; XREF OUT: READ_WRITE to 00ff83e9
00020424  C1 11                                            and.b D0b,(A1)
; SYMBOL [DEFAULT Label] Global::LAB_00020426
; XREF IN: UNCONDITIONAL_JUMP from 00020418 | UNCONDITIONAL_JUMP from 0002041c
00020426  06 82 00 00 00 80                                addi.l #0x80,D2
0002042C  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 0000a37a
0002042E  10 39 00 00 A3 7A                                move.b (0x0000a37a).l,D0b
00020434  B4 80                                            cmp.l D0,D2
; XREF OUT: CONDITIONAL_JUMP to 00020440
00020436  63 08                                            bls.b 0x00020440
; XREF OUT: READ to 0000a37a | WRITE to 00ff83c7 | WRITE to 00ff83c6
00020438  14 B9 00 00 A3 7A                                move.b (0x0000a37a).l,(A2)
; XREF OUT: UNCONDITIONAL_JUMP to 00020442
0002043E  60 02                                            bra.b 0x00020442
; SYMBOL [DEFAULT Label] Global::LAB_00020440
; XREF IN: CONDITIONAL_JUMP from 00020436
; XREF OUT: WRITE to 00ff83c6
00020440  14 82                                            move.b D2b,(A2)
; SYMBOL [DEFAULT Label] Global::LAB_00020442
; XREF IN: UNCONDITIONAL_JUMP from 0002043e
00020442  53 8B                                            subq.l #0x1,A3
00020444  53 8A                                            subq.l #0x1,A2
00020446  53 03                                            subq.b #0x1,D3b
00020448  4A 03                                            tst.b D3b
; XREF OUT: CONDITIONAL_JUMP to 000203c0
0002044A  6C 00 FF 74                                      bge.w 0x000203c0
0002044E  4A 04                                            tst.b D4b
; XREF OUT: CONDITIONAL_JUMP to 00020462
00020450  67 10                                            beq.b 0x00020462
; XREF OUT: READ_WRITE to 00ff83e9
00020452  00 11 00 80                                      ori.b #-0x80,(A1)
; XREF OUT: READ_WRITE to 00ff84f7
00020456  00 28 00 01 00 01                                ori.b #0x1,(0x1,A0)
; XREF OUT: READ to Stack[-0x1c]
0002045C  4C DF 0C 7C                                      movem.l (SP)+,{  D2 D3 D4 D5 D6 A2 A3}
00020460  4E 75                                            rts
; SYMBOL [DEFAULT Label] Global::LAB_00020462
; XREF IN: CONDITIONAL_JUMP from 00020450
; XREF OUT: READ_WRITE to 00ff83e9
00020462  02 11 00 7F                                      andi.b #0x7f,(A1)
; XREF OUT: READ_WRITE to 00ff84f7
00020466  02 28 00 FE 00 01                                andi.b #-0x2,(0x1,A0)
; XREF OUT: READ to Stack[-0x1c]
0002046C  4C DF 0C 7C                                      movem.l (SP)+,{  D2 D3 D4 D5 D6 A2 A3}
00020470  4E 75                                            rts
; END FUNCTION BODY RANGE 0002034e PROVISIONAL_CAL_CONSUMER_02034E

; FUNCTION 0002093c get_Torque_Indicated BODY [[0002093c, 000209dd]]
; SYMBOL [USER_DEFINED Function] Global::get_Torque_Indicated
; PLATE: BMS46 catalog label; kind=function; confidence=HIGH_CONFIDENCE; source=BMS46_Q28G_functions_catalog
; XREF IN: UNCONDITIONAL_CALL from 00010bfe
0002093C  48 E7 30 30                                      movem.l {  A3 A2 D3 D2},-(SP)
00020940  24 7C 00 FF 85 A1                                movea.l #0xff85a1,A2
00020946  26 7C 00 FF 85 9E                                movea.l #0xff859e,A3
0002094C  74 00                                            moveq #0x0,D2
; XREF OUT: READ to 00ff8418
0002094E  14 39 00 FF 84 18                                move.b (0x00ff8418).l,D2b
00020954  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff8407
00020956  10 39 00 FF 84 07                                move.b (0x00ff8407).l,D0b
0002095C  94 40                                            sub.w D0w,D2w
0002095E  4A 42                                            tst.w D2w
; XREF OUT: CONDITIONAL_JUMP to 00020964
00020960  6C 02                                            bge.b 0x00020964
00020962  42 42                                            clr.w D2w
; SYMBOL [DEFAULT Label] Global::LAB_00020964
; XREF IN: CONDITIONAL_JUMP from 00020960
00020964  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff85a0
00020966  10 39 00 FF 85 A0                                move.b (0x00ff85a0).l,D0b
0002096C  32 02                                            move.w D2w,D1w
0002096E  48 C1                                            ext.l D1
00020970  90 81                                            sub.l D1,D0
00020972  24 00                                            move.l D0,D2
00020974  40 C0                                            move SR,D0w
00020976  36 00                                            move.w D0w,D3w
00020978  00 7C 07 00                                      ori #0x700,SR
0002097C  4A 82                                            tst.l D2
; XREF OUT: CONDITIONAL_JUMP to 00020984
0002097E  6C 04                                            bge.b 0x00020984
; XREF OUT: WRITE to 00ff85a1
00020980  42 12                                            clr.b (A2)
; XREF OUT: UNCONDITIONAL_JUMP to 00020994
00020982  60 10                                            bra.b 0x00020994
; SYMBOL [DEFAULT Label] Global::LAB_00020984
; XREF IN: CONDITIONAL_JUMP from 0002097e
00020984  0C 82 00 00 00 FF                                cmpi.l #0xff,D2
; XREF OUT: CONDITIONAL_JUMP to 00020992
0002098A  6F 06                                            ble.b 0x00020992
; XREF OUT: WRITE to 00ff85a1
0002098C  14 BC 00 FF                                      move.b #-0x1,(A2)
; XREF OUT: UNCONDITIONAL_JUMP to 00020994
00020990  60 02                                            bra.b 0x00020994
; SYMBOL [DEFAULT Label] Global::LAB_00020992
; XREF IN: CONDITIONAL_JUMP from 0002098a
; XREF OUT: WRITE to 00ff85a1
00020992  14 82                                            move.b D2b,(A2)
; SYMBOL [DEFAULT Label] Global::LAB_00020994
; XREF IN: UNCONDITIONAL_JUMP from 00020982 | UNCONDITIONAL_JUMP from 00020990
; XREF OUT: WRITE to 00ff85a4 | READ to 00ff85a1
00020994  13 D2 00 FF 85 A4                                move.b (A2),(0x00ff85a4).l
; XREF OUT: DATA to 00009a62
0002099A  48 79 00 00 9A 62                                pea (0x9a62).l
; XREF OUT: UNCONDITIONAL_CALL to 00015a42
000209A0  4E B9 00 01 5A 42                                jsr 0x00015a42.l
000209A6  58 8F                                            addq.l #0x4,SP
; XREF OUT: WRITE to 00ff859e
000209A8  16 80                                            move.b D0b,(A3)
; XREF OUT: WRITE to 00ff8232
000209AA  33 C3 00 FF 82 32                                move.w D3w,(0x00ff8232).l
; XREF OUT: READ to 00ff8232
000209B0  46 F9 00 FF 82 32                                move (0x00ff8232).l,SR
; XREF OUT: UNCONDITIONAL_CALL to 00019ac4
000209B6  4E B9 00 01 9A C4                                jsr 0x00019ac4.l
000209BC  72 00                                            moveq #0x0,D1
; XREF OUT: READ to 00ff859d
000209BE  12 39 00 FF 85 9D                                move.b (0x00ff859d).l,D1b
000209C4  C0 C1                                            mulu.w D1w,D0
000209C6  72 00                                            moveq #0x0,D1
; XREF OUT: READ to 00ff859e
000209C8  12 13                                            move.b (A3),D1b
000209CA  4C 01 00 00                                      mulu.l D1,D0
000209CE  72 10                                            moveq #0x10,D1
000209D0  E2 A0                                            asr.l D1,D0
; XREF OUT: WRITE to 00ff859c
000209D2  13 C0 00 FF 85 9C                                move.b D0b,(0x00ff859c).l
; XREF OUT: READ to Stack[-0x10]
000209D8  4C DF 0C 0C                                      movem.l (SP)+,{  D2 D3 A2 A3}
000209DC  4E 75                                            rts
; END FUNCTION BODY RANGE 0002093c get_Torque_Indicated

; FUNCTION 00021114 PROVISIONAL_CAL_CONSUMER_021114 BODY [[00021114, 0002117f]]
; SYMBOL [USER_DEFINED Function] Global::PROVISIONAL_CAL_CONSUMER_021114
; PLATE: BMS46 catalog label; kind=function; confidence=HIGH_CONFIDENCE; source=BMS46_Q28G_functions_catalog
; XREF IN: UNCONDITIONAL_CALL from 00010ba2
00021114  22 7C 00 FF 85 C4                                movea.l #0xff85c4,A1
0002111A  20 7C 00 FF 85 C2                                movea.l #0xff85c2,A0
; XREF OUT: READ to 00ff84a2
00021120  4A 39 00 FF 84 A2                                tst.b (0x00ff84a2).l
; XREF OUT: CONDITIONAL_JUMP to 00021140
00021126  66 18                                            bne.b 0x00021140
; XREF OUT: READ to 00ff85c4
00021128  08 11 00 05                                      btst.b 0x5,(A1)
; XREF OUT: CONDITIONAL_JUMP to 00021148
0002112C  66 1A                                            bne.b 0x00021148
; XREF OUT: READ_WRITE to 00ff85c4
0002112E  00 11 00 20                                      ori.b #0x20,(A1)
00021132  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00009a59
00021134  10 39 00 00 9A 59                                move.b (0x00009a59).l,D0b
; XREF OUT: DATA to 00007f80
0002113A  EF 48                                            lsl.w #0x7,D0w
; XREF OUT: WRITE to 00ff85c2 | DATA to 00007f80
0002113C  30 80                                            move.w D0w,(A0)
; XREF OUT: UNCONDITIONAL_JUMP to 00021148
0002113E  60 08                                            bra.b 0x00021148
; SYMBOL [DEFAULT Label] Global::LAB_00021140
; XREF IN: CONDITIONAL_JUMP from 00021126
; XREF OUT: READ_WRITE to 00ff85c4
00021140  02 11 00 DF                                      andi.b #-0x21,(A1)
; XREF OUT: READ_WRITE to 00ff85c4
00021144  02 11 00 BF                                      andi.b #-0x41,(A1)
; SYMBOL [DEFAULT Label] Global::LAB_00021148
; XREF IN: CONDITIONAL_JUMP from 0002112c | UNCONDITIONAL_JUMP from 0002113e
; XREF OUT: READ to 00ff85c4
00021148  08 11 00 06                                      btst.b 0x6,(A1)
; XREF OUT: CONDITIONAL_JUMP to 00021156
0002114C  67 08                                            beq.b 0x00021156
; XREF OUT: READ to 00009a5c
0002114E  12 39 00 00 9A 5C                                move.b (0x00009a5c).l,D1b
; XREF OUT: UNCONDITIONAL_JUMP to 0002115c
00021154  60 06                                            bra.b 0x0002115c
; SYMBOL [DEFAULT Label] Global::LAB_00021156
; XREF IN: CONDITIONAL_JUMP from 0002114c
; XREF OUT: READ to 00009a5b
00021156  12 39 00 00 9A 5B                                move.b (0x00009a5b).l,D1b
; SYMBOL [DEFAULT Label] Global::LAB_0002115c
; XREF IN: UNCONDITIONAL_JUMP from 00021154
; XREF OUT: READ to 00ff8334
0002115C  B2 39 00 FF 83 34                                cmp.b (0x00ff8334).l,D1b
; XREF OUT: CONDITIONAL_JUMP to 0002116a
00021162  64 06                                            bcc.b 0x0002116a
; XREF OUT: READ_WRITE to 00ff85c4
00021164  02 11 00 7F                                      andi.b #0x7f,(A1)
; XREF OUT: UNCONDITIONAL_JUMP to 0002116e
00021168  60 04                                            bra.b 0x0002116e
; SYMBOL [DEFAULT Label] Global::LAB_0002116a
; XREF IN: CONDITIONAL_JUMP from 00021162
; XREF OUT: READ_WRITE to 00ff85c4
0002116A  00 11 00 80                                      ori.b #-0x80,(A1)
; SYMBOL [DEFAULT Label] Global::LAB_0002116e
; XREF IN: UNCONDITIONAL_JUMP from 00021168
; XREF OUT: READ to 00ff85c2
0002116E  4A 50                                            tst.w (A0)
; XREF OUT: CONDITIONAL_JUMP to 0002117a
00021170  67 08                                            beq.b 0x0002117a
; XREF OUT: READ_WRITE to 00ff85c2 | DATA to 00007f7f
00021172  53 50                                            subq.w #0x1,(A0)
; XREF OUT: READ_WRITE to 00ff85c4
00021174  02 11 00 BF                                      andi.b #-0x41,(A1)
00021178  4E 75                                            rts
; SYMBOL [DEFAULT Label] Global::LAB_0002117a
; XREF IN: CONDITIONAL_JUMP from 00021170
; XREF OUT: READ_WRITE to 00ff85c4
0002117A  00 11 00 40                                      ori.b #0x40,(A1)
0002117E  4E 75                                            rts
; END FUNCTION BODY RANGE 00021114 PROVISIONAL_CAL_CONSUMER_021114

; FUNCTION 0001c80a activate_RPM_limiter BODY [[0001c80a, 0001cc7d]]
; SYMBOL [USER_DEFINED Function] Global::activate_RPM_limiter
; PLATE: BMS46 catalog label; kind=function; confidence=HIGH_CONFIDENCE; source=BMS46_Q28G_functions_catalog
; XREF IN: UNCONDITIONAL_CALL from 00010902
0001C80A  48 E7 3E 3C                                      movem.l {  A5 A4 A3 A2 D6 D5 D4 D3 D2},-(SP)
0001C80E  24 7C 00 FF 84 E5                                movea.l #0xff84e5,A2
0001C814  26 7C 00 FF 84 ED                                movea.l #0xff84ed,A3
0001C81A  28 7C 00 FF 84 F0                                movea.l #0xff84f0,A4
0001C820  2A 7C 00 FF 84 F6                                movea.l #0xff84f6,A5
; XREF OUT: READ to 00ff8334
0001C826  18 39 00 FF 83 34                                move.b (0x00ff8334).l,D4b
; XREF OUT: READ to 00ff8338
0001C82C  34 39 00 FF 83 38                                move.w (0x00ff8338).l,D2w
; XREF OUT: READ to 00ff837c
0001C832  1C 39 00 FF 83 7C                                move.b (0x00ff837c).l,D6b
; XREF OUT: READ to 00ff832d
0001C838  16 39 00 FF 83 2D                                move.b (0x00ff832d).l,D3b
; XREF OUT: READ to 0000a3b7
0001C83E  1A 39 00 00 A3 B7                                move.b (0x0000a3b7).l,D5b
0001C844  70 00                                            moveq #0x0,D0
0001C846  10 05                                            move.b D5b,D0b
0001C848  72 00                                            moveq #0x0,D1
; XREF OUT: READ to 0000a3b9
0001C84A  12 39 00 00 A3 B9                                move.b (0x0000a3b9).l,D1b
0001C850  90 81                                            sub.l D1,D0
0001C852  72 00                                            moveq #0x0,D1
0001C854  12 03                                            move.b D3b,D1b
0001C856  B0 81                                            cmp.l D1,D0
; XREF OUT: CONDITIONAL_JUMP to 0001c86a
0001C858  6F 10                                            ble.b 0x0001c86a
; XREF OUT: READ_WRITE to 00ff84ed
0001C85A  02 13 00 F7                                      andi.b #-0x9,(A3)
; XREF OUT: READ_WRITE to 00ff84ed
0001C85E  02 13 00 FB                                      andi.b #-0x5,(A3)
; XREF OUT: READ_WRITE to 00ff84f7
0001C862  02 2D 00 F7 00 01                                andi.b #-0x9,(0x1,A5)
; XREF OUT: UNCONDITIONAL_JUMP to 0001c8de
0001C868  60 74                                            bra.b 0x0001c8de
; SYMBOL [DEFAULT Label] Global::LAB_0001c86a
; XREF IN: CONDITIONAL_JUMP from 0001c858
0001C86A  B6 05                                            cmp.b D5b,D3b
; XREF OUT: CONDITIONAL_JUMP to 0001c874
0001C86C  64 06                                            bcc.b 0x0001c874
; XREF OUT: READ_WRITE to 00ff84ed
0001C86E  02 13 00 F7                                      andi.b #-0x9,(A3)
; XREF OUT: UNCONDITIONAL_JUMP to 0001c8de
0001C872  60 6A                                            bra.b 0x0001c8de
; SYMBOL [DEFAULT Label] Global::LAB_0001c874
; XREF IN: CONDITIONAL_JUMP from 0001c86c
0001C874  70 00                                            moveq #0x0,D0
0001C876  10 05                                            move.b D5b,D0b
0001C878  72 00                                            moveq #0x0,D1
; XREF OUT: READ to 0000a3b8
0001C87A  12 39 00 00 A3 B8                                move.b (0x0000a3b8).l,D1b
0001C880  D0 81                                            add.l D1,D0
0001C882  72 00                                            moveq #0x0,D1
0001C884  12 03                                            move.b D3b,D1b
0001C886  B0 81                                            cmp.l D1,D0
; XREF OUT: CONDITIONAL_JUMP to 0001c89a
0001C888  6C 10                                            bge.b 0x0001c89a
; XREF OUT: READ_WRITE to 00ff84ed
0001C88A  00 13 00 08                                      ori.b #0x8,(A3)
; XREF OUT: READ_WRITE to 00ff84ed
0001C88E  00 13 00 04                                      ori.b #0x4,(A3)
; XREF OUT: READ_WRITE to 00ff84f7
0001C892  00 2D 00 08 00 01                                ori.b #0x8,(0x1,A5)
; XREF OUT: UNCONDITIONAL_JUMP to 0001c8de
0001C898  60 44                                            bra.b 0x0001c8de
; SYMBOL [DEFAULT Label] Global::LAB_0001c89a
; XREF IN: CONDITIONAL_JUMP from 0001c888
0001C89A  B6 05                                            cmp.b D5b,D3b
; XREF OUT: CONDITIONAL_JUMP to 0001c8de
0001C89C  63 40                                            bls.b 0x0001c8de
; XREF OUT: READ to 00ff84e3
0001C89E  BC 39 00 FF 84 E3                                cmp.b (0x00ff84e3).l,D6b
; XREF OUT: CONDITIONAL_JUMP to 0001c8de
0001C8A4  63 38                                            bls.b 0x0001c8de
; XREF OUT: READ_WRITE to 00ff84ed
0001C8A6  00 13 00 04                                      ori.b #0x4,(A3)
; XREF OUT: READ_WRITE to 00ff84f7
0001C8AA  00 2D 00 08 00 01                                ori.b #0x8,(0x1,A5)
; XREF OUT: READ to 00ff84f1
0001C8B0  4A 39 00 FF 84 F1                                tst.b (0x00ff84f1).l
; XREF OUT: CONDITIONAL_JUMP to 0001c8c0
0001C8B6  67 08                                            beq.b 0x0001c8c0
; XREF OUT: READ_WRITE to 00ff84f1
0001C8B8  53 39 00 FF 84 F1                                subq.b #0x1,(0x00ff84f1).l
; XREF OUT: UNCONDITIONAL_JUMP to 0001c8de
0001C8BE  60 1E                                            bra.b 0x0001c8de
; SYMBOL [DEFAULT Label] Global::LAB_0001c8c0
; XREF IN: CONDITIONAL_JUMP from 0001c8b6
; XREF OUT: READ to 0000a3b5 | WRITE to 00ff84f1
0001C8C0  13 F9 00 00 A3 B5 00 FF 84 F1                    move.b (0x0000a3b5).l,(0x00ff84f1).l
; XREF OUT: READ to 00ff84f0
0001C8CA  10 14                                            move.b (A4),D0b
; XREF OUT: READ to 0000a3b6
0001C8CC  B0 39 00 00 A3 B6                                cmp.b (0x0000a3b6).l,D0b
; XREF OUT: CONDITIONAL_JUMP to 0001c8d8
0001C8D2  64 04                                            bcc.b 0x0001c8d8
; XREF OUT: READ_WRITE to 00ff84f0
0001C8D4  52 14                                            addq.b #0x1,(A4)
; XREF OUT: UNCONDITIONAL_JUMP to 0001c8de
0001C8D6  60 06                                            bra.b 0x0001c8de
; SYMBOL [DEFAULT Label] Global::LAB_0001c8d8
; XREF IN: CONDITIONAL_JUMP from 0001c8d2
; XREF OUT: READ to 0000a3b6 | WRITE to 00ff84f0
0001C8D8  18 B9 00 00 A3 B6                                move.b (0x0000a3b6).l,(A4)
; SYMBOL [DEFAULT Label] Global::LAB_0001c8de
; XREF IN: UNCONDITIONAL_JUMP from 0001c868 | UNCONDITIONAL_JUMP from 0001c872 | UNCONDITIONAL_JUMP from 0001c898 | CONDITIONAL_JUMP from 0001c89c | CONDITIONAL_JUMP from 0001c8a4 | UNCONDITIONAL_JUMP from 0001c8be | UNCONDITIONAL_JUMP from 0001c8d6
; XREF OUT: READ to 00ff84ed
0001C8DE  08 13 00 02                                      btst.b 0x2,(A3)
; XREF OUT: CONDITIONAL_JUMP to 0001c92c
0001C8E2  67 48                                            beq.b 0x0001c92c
; XREF OUT: READ to 00ff84ed
0001C8E4  08 13 00 03                                      btst.b 0x3,(A3)
; XREF OUT: CONDITIONAL_JUMP to 0001c8f2
0001C8E8  67 08                                            beq.b 0x0001c8f2
; XREF OUT: WRITE to 00ff84ef
0001C8EA  42 39 00 FF 84 EF                                clr.b (0x00ff84ef).l
; XREF OUT: UNCONDITIONAL_JUMP to 0001c8fc
0001C8F0  60 0A                                            bra.b 0x0001c8fc
; SYMBOL [DEFAULT Label] Global::LAB_0001c8f2
; XREF IN: CONDITIONAL_JUMP from 0001c8e8
; XREF OUT: READ to 00ff84e4 | WRITE to 00ff84ef
0001C8F2  13 F9 00 FF 84 E4 00 FF 84 EF                    move.b (0x00ff84e4).l,(0x00ff84ef).l
; SYMBOL [DEFAULT Label] Global::LAB_0001c8fc
; XREF IN: UNCONDITIONAL_JUMP from 0001c8f0
; XREF OUT: READ to 00ff84f1
0001C8FC  4A 39 00 FF 84 F1                                tst.b (0x00ff84f1).l
; XREF OUT: CONDITIONAL_JUMP to 0001c90c
0001C902  67 08                                            beq.b 0x0001c90c
; XREF OUT: READ_WRITE to 00ff84f1
0001C904  53 39 00 FF 84 F1                                subq.b #0x1,(0x00ff84f1).l
; XREF OUT: UNCONDITIONAL_JUMP to 0001c936
0001C90A  60 2A                                            bra.b 0x0001c936
; SYMBOL [DEFAULT Label] Global::LAB_0001c90c
; XREF IN: CONDITIONAL_JUMP from 0001c902
; XREF OUT: READ to 0000a3b5 | WRITE to 00ff84f1
0001C90C  13 F9 00 00 A3 B5 00 FF 84 F1                    move.b (0x0000a3b5).l,(0x00ff84f1).l
; XREF OUT: READ to 00ff84f0
0001C916  10 14                                            move.b (A4),D0b
; XREF OUT: READ to 0000a3b6
0001C918  B0 39 00 00 A3 B6                                cmp.b (0x0000a3b6).l,D0b
; XREF OUT: CONDITIONAL_JUMP to 0001c924
0001C91E  64 04                                            bcc.b 0x0001c924
; XREF OUT: READ_WRITE to 00ff84f0
0001C920  52 14                                            addq.b #0x1,(A4)
; XREF OUT: UNCONDITIONAL_JUMP to 0001c936
0001C922  60 12                                            bra.b 0x0001c936
; SYMBOL [DEFAULT Label] Global::LAB_0001c924
; XREF IN: CONDITIONAL_JUMP from 0001c91e
; XREF OUT: READ to 0000a3b6 | WRITE to 00ff84f0
0001C924  18 B9 00 00 A3 B6                                move.b (0x0000a3b6).l,(A4)
; XREF OUT: UNCONDITIONAL_JUMP to 0001c936
0001C92A  60 0A                                            bra.b 0x0001c936
; SYMBOL [DEFAULT Label] Global::LAB_0001c92c
; XREF IN: CONDITIONAL_JUMP from 0001c8e2
; XREF OUT: WRITE to 00ff84ef
0001C92C  13 FC 00 80 00 FF 84 EF                          move.b #-0x80,(0x00ff84ef).l
; XREF OUT: WRITE to 00ff84f0
0001C934  42 14                                            clr.b (A4)
; SYMBOL [DEFAULT Label] Global::LAB_0001c936
; XREF IN: UNCONDITIONAL_JUMP from 0001c90a | UNCONDITIONAL_JUMP from 0001c922 | UNCONDITIONAL_JUMP from 0001c92a
; XREF OUT: UNCONDITIONAL_CALL to 0001910e
0001C936  4E B9 00 01 91 0E                                jsr 0x0001910e.l
; XREF OUT: READ to 00ff84ea
0001C93C  16 39 00 FF 84 EA                                move.b (0x00ff84ea).l,D3b
0001C942  B8 03                                            cmp.b D3b,D4b
; XREF OUT: CONDITIONAL_JUMP to 0001c9ca
0001C944  65 00 00 84                                      bcs.w 0x0001c9ca
; XREF OUT: READ to 00ffffd4
0001C948  30 39 00 FF FF D4                                move.w (0x00ffffd4).l,D0w
; XREF OUT: READ to 00ffffd6
0001C94E  B0 79 00 FF FF D6                                cmp.w (0x00ffffd6).l,D0w
; XREF OUT: CONDITIONAL_JUMP to 0001c96c
0001C954  66 16                                            bne.b 0x0001c96c
; XREF OUT: READ to 00ffffd2
0001C956  4A 79 00 FF FF D2                                tst.w (0x00ffffd2).l
; XREF OUT: CONDITIONAL_JUMP to 0001c96c
0001C95C  66 0E                                            bne.b 0x0001c96c
; XREF OUT: DATA to Stack[-0x28]
0001C95E  42 A7                                            clr.l -(SP)
0001C960  48 78 00 0D                                      pea (0xd).w
; XREF OUT: UNCONDITIONAL_CALL to 0001863a
0001C964  4E B9 00 01 86 3A                                jsr 0x0001863a.l
0001C96A  50 8F                                            addq.l #0x8,SP
; SYMBOL [DEFAULT Label] Global::LAB_0001c96c
; XREF IN: CONDITIONAL_JUMP from 0001c954 | CONDITIONAL_JUMP from 0001c95c
; XREF OUT: READ to 0000a3ae
0001C96C  B8 39 00 00 A3 AE                                cmp.b (0x0000a3ae).l,D4b
; XREF OUT: CONDITIONAL_JUMP to 0001c9ba
0001C972  63 46                                            bls.b 0x0001c9ba
; XREF OUT: READ to 00ff833b
0001C974  08 39 00 07 00 FF 83 3B                          btst.b 0x7,(0x00ff833b).l
; XREF OUT: CONDITIONAL_JUMP to 0001c9ba
0001C97C  66 3C                                            bne.b 0x0001c9ba
; XREF OUT: READ to 00ff8276
0001C97E  4A 79 00 FF 82 76                                tst.w (0x00ff8276).l
; XREF OUT: CONDITIONAL_JUMP to 0001c9ba
0001C984  66 34                                            bne.b 0x0001c9ba
; XREF OUT: READ to 00ff985c
0001C986  B4 79 00 FF 98 5C                                cmp.w (0x00ff985c).l,D2w
; XREF OUT: CONDITIONAL_JUMP to 0001c99e
0001C98C  63 10                                            bls.b 0x0001c99e
; XREF OUT: WRITE to 00ff985c
0001C98E  33 C2 00 FF 98 5C                                move.w D2w,(0x00ff985c).l
; XREF OUT: READ to 00ff9850 | WRITE to 00ff9860
0001C994  33 F9 00 FF 98 50 00 FF 98 60                    move.w (0x00ff9850).l,(0x00ff9860).l
; SYMBOL [DEFAULT Label] Global::LAB_0001c99e
; XREF IN: CONDITIONAL_JUMP from 0001c98c
; XREF OUT: READ to 00ff84ed
0001C99E  08 13 00 07                                      btst.b 0x7,(A3)
; XREF OUT: CONDITIONAL_JUMP to 0001c9be
0001C9A2  66 1A                                            bne.b 0x0001c9be
; XREF OUT: READ_WRITE to 00ff84ed
0001C9A4  00 13 00 80                                      ori.b #-0x80,(A3)
; XREF OUT: READ to 00ff985e
0001C9A8  0C 39 00 FF 00 FF 98 5E                          cmpi.b #-0x1,(0x00ff985e).l
; XREF OUT: CONDITIONAL_JUMP to 0001c9be
0001C9B0  64 0C                                            bcc.b 0x0001c9be
; XREF OUT: READ_WRITE to 00ff985e
0001C9B2  52 39 00 FF 98 5E                                addq.b #0x1,(0x00ff985e).l
; XREF OUT: UNCONDITIONAL_JUMP to 0001c9be
0001C9B8  60 04                                            bra.b 0x0001c9be
; SYMBOL [DEFAULT Label] Global::LAB_0001c9ba
; XREF IN: CONDITIONAL_JUMP from 0001c972 | CONDITIONAL_JUMP from 0001c97c | CONDITIONAL_JUMP from 0001c984
; XREF OUT: READ_WRITE to 00ff84ed
0001C9BA  02 13 00 7F                                      andi.b #0x7f,(A3)
; SYMBOL [DEFAULT Label] Global::LAB_0001c9be
; XREF IN: CONDITIONAL_JUMP from 0001c9a2 | CONDITIONAL_JUMP from 0001c9b0 | UNCONDITIONAL_JUMP from 0001c9b8
; XREF OUT: READ_WRITE to 00ff84e5
0001C9BE  00 12 00 04                                      ori.b #0x4,(A2)
; XREF OUT: READ_WRITE to 00ff84f7
0001C9C2  00 2D 00 02 00 01                                ori.b #0x2,(0x1,A5)
; XREF OUT: UNCONDITIONAL_JUMP to 0001ca00
0001C9C8  60 36                                            bra.b 0x0001ca00
; SYMBOL [DEFAULT Label] Global::LAB_0001c9ca
; XREF IN: CONDITIONAL_JUMP from 0001c944
0001C9CA  70 00                                            moveq #0x0,D0
0001C9CC  10 03                                            move.b D3b,D0b
0001C9CE  72 00                                            moveq #0x0,D1
; XREF OUT: READ to 0000a3af
0001C9D0  12 39 00 00 A3 AF                                move.b (0x0000a3af).l,D1b
0001C9D6  90 81                                            sub.l D1,D0
0001C9D8  72 00                                            moveq #0x0,D1
0001C9DA  12 04                                            move.b D4b,D1b
0001C9DC  B0 81                                            cmp.l D1,D0
; XREF OUT: CONDITIONAL_JUMP to 0001ca00
0001C9DE  6D 20                                            blt.b 0x0001ca00
; XREF OUT: READ to 00ff84e5
0001C9E0  08 12 00 02                                      btst.b 0x2,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001ca00
0001C9E4  67 1A                                            beq.b 0x0001ca00
0001C9E6  48 78 00 01                                      pea (0x1).w
0001C9EA  48 78 00 0D                                      pea (0xd).w
; XREF OUT: UNCONDITIONAL_CALL to 0001863a
0001C9EE  4E B9 00 01 86 3A                                jsr 0x0001863a.l
0001C9F4  50 8F                                            addq.l #0x8,SP
; XREF OUT: READ_WRITE to 00ff84e5
0001C9F6  02 12 00 FB                                      andi.b #-0x5,(A2)
; XREF OUT: READ_WRITE to 00ff84f7
0001C9FA  02 2D 00 FD 00 01                                andi.b #-0x3,(0x1,A5)
; SYMBOL [DEFAULT Label] Global::LAB_0001ca00
; XREF IN: UNCONDITIONAL_JUMP from 0001c9c8 | CONDITIONAL_JUMP from 0001c9de | CONDITIONAL_JUMP from 0001c9e4
; XREF OUT: READ to 00ff84a2
0001CA00  4A 39 00 FF 84 A2                                tst.b (0x00ff84a2).l
; XREF OUT: CONDITIONAL_JUMP to 0001ca24
0001CA06  66 1C                                            bne.b 0x0001ca24
; XREF OUT: READ to 00ff84f5
0001CA08  4A 39 00 FF 84 F5                                tst.b (0x00ff84f5).l
; XREF OUT: CONDITIONAL_JUMP to 0001ca20
0001CA0E  67 10                                            beq.b 0x0001ca20
; XREF OUT: READ to 00ff84a2
0001CA10  4A 39 00 FF 84 A2                                tst.b (0x00ff84a2).l
; XREF OUT: CONDITIONAL_JUMP to 0001ca20
0001CA16  66 08                                            bne.b 0x0001ca20
; XREF OUT: READ_WRITE to 00ff84f5
0001CA18  53 39 00 FF 84 F5                                subq.b #0x1,(0x00ff84f5).l
; XREF OUT: UNCONDITIONAL_JUMP to 0001ca24
0001CA1E  60 04                                            bra.b 0x0001ca24
; SYMBOL [DEFAULT Label] Global::LAB_0001ca20
; XREF IN: CONDITIONAL_JUMP from 0001ca0e | CONDITIONAL_JUMP from 0001ca16
; XREF OUT: READ_WRITE to 00ff84ed
0001CA20  00 13 00 20                                      ori.b #0x20,(A3)
; SYMBOL [DEFAULT Label] Global::LAB_0001ca24
; XREF IN: CONDITIONAL_JUMP from 0001ca06 | UNCONDITIONAL_JUMP from 0001ca1e
; XREF OUT: READ to 00ff84e5
0001CA24  08 12 00 01                                      btst.b 0x1,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001ca42
0001CA28  67 18                                            beq.b 0x0001ca42
; XREF OUT: READ to 00ff84e6
0001CA2A  4A 39 00 FF 84 E6                                tst.b (0x00ff84e6).l
; XREF OUT: CONDITIONAL_JUMP to 0001ca3a
0001CA30  67 08                                            beq.b 0x0001ca3a
; XREF OUT: READ_WRITE to 00ff84e6
0001CA32  53 39 00 FF 84 E6                                subq.b #0x1,(0x00ff84e6).l
; XREF OUT: UNCONDITIONAL_JUMP to 0001ca42
0001CA38  60 08                                            bra.b 0x0001ca42
; SYMBOL [DEFAULT Label] Global::LAB_0001ca3a
; XREF IN: CONDITIONAL_JUMP from 0001ca30
; XREF OUT: READ_WRITE to 00ff84e5
0001CA3A  02 12 00 FD                                      andi.b #-0x3,(A2)
; XREF OUT: READ_WRITE to 00ff84e5
0001CA3E  00 12 00 20                                      ori.b #0x20,(A2)
; SYMBOL [DEFAULT Label] Global::LAB_0001ca42
; XREF IN: CONDITIONAL_JUMP from 0001ca28 | UNCONDITIONAL_JUMP from 0001ca38
0001CA42  74 00                                            moveq #0x0,D2
; XREF OUT: READ to 00ff84dc
0001CA44  14 39 00 FF 84 DC                                move.b (0x00ff84dc).l,D2b
; XREF OUT: READ to 00ff8359
0001CA4A  10 39 00 FF 83 59                                move.b (0x00ff8359).l,D0b
0001CA50  49 C0                                            extb.l D0
0001CA52  72 FF                                            moveq #-0x1,D1
0001CA54  B2 80                                            cmp.l D0,D1
; XREF OUT: CONDITIONAL_JUMP to 0001ca62
0001CA56  66 0A                                            bne.b 0x0001ca62
0001CA58  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff84dd
0001CA5A  10 39 00 FF 84 DD                                move.b (0x00ff84dd).l,D0b
0001CA60  D4 40                                            add.w D0w,D2w
; SYMBOL [DEFAULT Label] Global::LAB_0001ca62
; XREF IN: CONDITIONAL_JUMP from 0001ca56
0001CA62  0C 42 00 FF                                      cmpi.w #0xff,D2w
; XREF OUT: CONDITIONAL_JUMP to 0001ca6c
0001CA66  63 04                                            bls.b 0x0001ca6c
0001CA68  34 3C 00 FF                                      move.w #0xff,D2w
; SYMBOL [DEFAULT Label] Global::LAB_0001ca6c
; XREF IN: CONDITIONAL_JUMP from 0001ca66
; XREF OUT: WRITE to 00ff84e9
0001CA6C  13 C2 00 FF 84 E9                                move.b D2b,(0x00ff84e9).l
; XREF OUT: READ to 00ff8498
0001CA72  08 39 00 00 00 FF 84 98                          btst.b 0x0,(0x00ff8498).l
; XREF OUT: CONDITIONAL_JUMP to 0001cab4
0001CA7A  66 38                                            bne.b 0x0001cab4
; XREF OUT: READ to 00ff84ed
0001CA7C  08 13 00 01                                      btst.b 0x1,(A3)
; XREF OUT: CONDITIONAL_JUMP to 0001cab4
0001CA80  66 32                                            bne.b 0x0001cab4
; XREF OUT: READ to 00ff84ed
0001CA82  08 13 00 00                                      btst.b 0x0,(A3)
; XREF OUT: CONDITIONAL_JUMP to 0001cab4
0001CA86  67 2C                                            beq.b 0x0001cab4
; XREF OUT: READ_WRITE to 00ff84ed
0001CA88  00 13 00 02                                      ori.b #0x2,(A3)
; XREF OUT: READ to 0000a3b3
0001CA8C  10 39 00 00 A3 B3                                move.b (0x0000a3b3).l,D0b
; XREF OUT: READ to 0000a3b1
0001CA92  B0 39 00 00 A3 B1                                cmp.b (0x0000a3b1).l,D0b
; XREF OUT: CONDITIONAL_JUMP to 0001caae
0001CA98  63 14                                            bls.b 0x0001caae
; XREF OUT: READ to 0000a3b3
0001CA9A  10 39 00 00 A3 B3                                move.b (0x0000a3b3).l,D0b
; XREF OUT: READ to 0000a3b1
0001CAA0  90 39 00 00 A3 B1                                sub.b (0x0000a3b1).l,D0b
; XREF OUT: WRITE to 00ff84ec
0001CAA6  13 C0 00 FF 84 EC                                move.b D0b,(0x00ff84ec).l
; XREF OUT: UNCONDITIONAL_JUMP to 0001cab4
0001CAAC  60 06                                            bra.b 0x0001cab4
; SYMBOL [DEFAULT Label] Global::LAB_0001caae
; XREF IN: CONDITIONAL_JUMP from 0001ca98
; XREF OUT: WRITE to 00ff84ec
0001CAAE  42 39 00 FF 84 EC                                clr.b (0x00ff84ec).l
; SYMBOL [DEFAULT Label] Global::LAB_0001cab4
; XREF IN: CONDITIONAL_JUMP from 0001ca7a | CONDITIONAL_JUMP from 0001ca80 | CONDITIONAL_JUMP from 0001ca86 | UNCONDITIONAL_JUMP from 0001caac
0001CAB4  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 0000a3b1
0001CAB6  10 39 00 00 A3 B1                                move.b (0x0000a3b1).l,D0b
0001CABC  D4 40                                            add.w D0w,D2w
0001CABE  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff84ec
0001CAC0  10 39 00 FF 84 EC                                move.b (0x00ff84ec).l,D0b
0001CAC6  D4 40                                            add.w D0w,D2w
0001CAC8  0C 42 00 FF                                      cmpi.w #0xff,D2w
; XREF OUT: CONDITIONAL_JUMP to 0001cad2
0001CACC  63 04                                            bls.b 0x0001cad2
0001CACE  34 3C 00 FF                                      move.w #0xff,D2w
; SYMBOL [DEFAULT Label] Global::LAB_0001cad2
; XREF IN: CONDITIONAL_JUMP from 0001cacc
; XREF OUT: WRITE to 00ff84eb
0001CAD2  13 C2 00 FF 84 EB                                move.b D2b,(0x00ff84eb).l
0001CAD8  74 00                                            moveq #0x0,D2
; XREF OUT: READ to 00ff84de
0001CADA  14 39 00 FF 84 DE                                move.b (0x00ff84de).l,D2b
0001CAE0  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 0000a3a8
0001CAE2  10 39 00 00 A3 A8                                move.b (0x0000a3a8).l,D0b
0001CAE8  D4 40                                            add.w D0w,D2w
0001CAEA  0C 42 00 FF                                      cmpi.w #0xff,D2w
; XREF OUT: CONDITIONAL_JUMP to 0001caf4
0001CAEE  63 04                                            bls.b 0x0001caf4
0001CAF0  34 3C 00 FF                                      move.w #0xff,D2w
; SYMBOL [DEFAULT Label] Global::LAB_0001caf4
; XREF IN: CONDITIONAL_JUMP from 0001caee
; XREF OUT: READ to 00ff8594
0001CAF4  08 39 00 05 00 FF 85 94                          btst.b 0x5,(0x00ff8594).l
; XREF OUT: CONDITIONAL_JUMP to 0001cb08
0001CAFC  67 0A                                            beq.b 0x0001cb08
; XREF OUT: READ to 00ff84ed
0001CAFE  08 13 00 04                                      btst.b 0x4,(A3)
; XREF OUT: CONDITIONAL_JUMP to 0001cb08
0001CB02  66 04                                            bne.b 0x0001cb08
; XREF OUT: READ_WRITE to 00ff84ed
0001CB04  00 13 00 10                                      ori.b #0x10,(A3)
; SYMBOL [DEFAULT Label] Global::LAB_0001cb08
; XREF IN: CONDITIONAL_JUMP from 0001cafc | CONDITIONAL_JUMP from 0001cb02
; XREF OUT: READ to 00ff84de
0001CB08  BC 39 00 FF 84 DE                                cmp.b (0x00ff84de).l,D6b
; XREF OUT: CONDITIONAL_JUMP to 0001cb1a
0001CB0E  65 0A                                            bcs.b 0x0001cb1a
; XREF OUT: READ to 00ff8498
0001CB10  08 39 00 00 00 FF 84 98                          btst.b 0x0,(0x00ff8498).l
; XREF OUT: CONDITIONAL_JUMP to 0001cb72
0001CB18  67 58                                            beq.b 0x0001cb72
; SYMBOL [DEFAULT Label] Global::LAB_0001cb1a
; XREF IN: CONDITIONAL_JUMP from 0001cb0e
; XREF OUT: READ to 00ff84eb
0001CB1A  B8 39 00 FF 84 EB                                cmp.b (0x00ff84eb).l,D4b
; XREF OUT: CONDITIONAL_JUMP to 0001cb72
0001CB20  63 50                                            bls.b 0x0001cb72
; XREF OUT: READ to 00ff8594
0001CB22  08 39 00 05 00 FF 85 94                          btst.b 0x5,(0x00ff8594).l
; XREF OUT: CONDITIONAL_JUMP to 0001cb72
0001CB2A  66 46                                            bne.b 0x0001cb72
; XREF OUT: READ to 00ff84ed
0001CB2C  08 13 00 05                                      btst.b 0x5,(A3)
; XREF OUT: CONDITIONAL_JUMP to 0001cb72
0001CB30  67 40                                            beq.b 0x0001cb72
; XREF OUT: READ to 00ff84e5
0001CB32  08 12 00 07                                      btst.b 0x7,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001cc10
0001CB36  66 00 00 D8                                      bne.w 0x0001cc10
; XREF OUT: READ_WRITE to 00ff84e5
0001CB3A  00 12 00 80                                      ori.b #-0x80,(A2)
; XREF OUT: READ to 00ff84df | WRITE to 00ff84e6
0001CB3E  13 F9 00 FF 84 DF 00 FF 84 E6                    move.b (0x00ff84df).l,(0x00ff84e6).l
; XREF OUT: READ_WRITE to 00ff84e5
0001CB48  02 12 00 DF                                      andi.b #-0x21,(A2)
; XREF OUT: READ_WRITE to 00ff84e5
0001CB4C  00 12 00 02                                      ori.b #0x2,(A2)
; XREF OUT: READ_WRITE to 00ff8414
0001CB50  00 39 00 01 00 FF 84 14                          ori.b #0x1,(0x00ff8414).l
; XREF OUT: READ_WRITE to 00ff8414
0001CB58  02 39 00 EF 00 FF 84 14                          andi.b #-0x11,(0x00ff8414).l
; XREF OUT: READ_WRITE to 00ff84ed
0001CB60  02 13 00 FD                                      andi.b #-0x3,(A3)
; XREF OUT: READ_WRITE to 00ff84ed
0001CB64  02 13 00 FE                                      andi.b #-0x2,(A3)
; XREF OUT: WRITE to 00ff84ec
0001CB68  42 39 00 FF 84 EC                                clr.b (0x00ff84ec).l
; XREF OUT: UNCONDITIONAL_JUMP to 0001cc10
0001CB6E  60 00 00 A0                                      bra.w 0x0001cc10
; SYMBOL [DEFAULT Label] Global::LAB_0001cb72
; XREF IN: CONDITIONAL_JUMP from 0001cb18 | CONDITIONAL_JUMP from 0001cb20 | CONDITIONAL_JUMP from 0001cb2a | CONDITIONAL_JUMP from 0001cb30
; XREF OUT: READ to 00ff84e9
0001CB72  B8 39 00 FF 84 E9                                cmp.b (0x00ff84e9).l,D4b
; XREF OUT: CONDITIONAL_JUMP to 0001cb9a
0001CB78  65 20                                            bcs.b 0x0001cb9a
; XREF OUT: READ to 00ff8498
0001CB7A  08 39 00 00 00 FF 84 98                          btst.b 0x0,(0x00ff8498).l
; XREF OUT: CONDITIONAL_JUMP to 0001cb90
0001CB82  66 0C                                            bne.b 0x0001cb90
0001CB84  70 00                                            moveq #0x0,D0
0001CB86  10 06                                            move.b D6b,D0b
0001CB88  72 00                                            moveq #0x0,D1
0001CB8A  32 02                                            move.w D2w,D1w
0001CB8C  B0 81                                            cmp.l D1,D0
; XREF OUT: CONDITIONAL_JUMP to 0001cb9a
0001CB8E  6E 0A                                            bgt.b 0x0001cb9a
; SYMBOL [DEFAULT Label] Global::LAB_0001cb90
; XREF IN: CONDITIONAL_JUMP from 0001cb82
; XREF OUT: READ to 00ff8594
0001CB90  08 39 00 05 00 FF 85 94                          btst.b 0x5,(0x00ff8594).l
; XREF OUT: CONDITIONAL_JUMP to 0001cc10
0001CB98  67 76                                            beq.b 0x0001cc10
; SYMBOL [DEFAULT Label] Global::LAB_0001cb9a
; XREF IN: CONDITIONAL_JUMP from 0001cb78 | CONDITIONAL_JUMP from 0001cb8e
; XREF OUT: READ to 00ff84e5
0001CB9A  08 12 00 07                                      btst.b 0x7,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001cc02
0001CB9E  67 62                                            beq.b 0x0001cc02
; XREF OUT: READ_WRITE to 00ff84e5
0001CBA0  02 12 00 7F                                      andi.b #0x7f,(A2)
; XREF OUT: WRITE to 00ff84e7
0001CBA4  42 39 00 FF 84 E7                                clr.b (0x00ff84e7).l
; XREF OUT: READ_WRITE to 00ff84e5
0001CBAA  02 12 00 EF                                      andi.b #-0x11,(A2)
; XREF OUT: READ to 00ff84e5
0001CBAE  08 12 00 06                                      btst.b 0x6,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001cc02
0001CBB2  66 4E                                            bne.b 0x0001cc02
; XREF OUT: READ to 00ff8594
0001CBB4  08 39 00 05 00 FF 85 94                          btst.b 0x5,(0x00ff8594).l
; XREF OUT: CONDITIONAL_JUMP to 0001cbc2
0001CBBC  66 04                                            bne.b 0x0001cbc2
; XREF OUT: READ_WRITE to 00ff84e5
0001CBBE  00 12 00 01                                      ori.b #0x1,(A2)
; SYMBOL [DEFAULT Label] Global::LAB_0001cbc2
; XREF IN: CONDITIONAL_JUMP from 0001cbbc
; XREF OUT: READ_WRITE to 00ff84e5
0001CBC2  00 12 00 40                                      ori.b #0x40,(A2)
; XREF OUT: READ_WRITE to 00ff8414
0001CBC6  00 39 00 02 00 FF 84 14                          ori.b #0x2,(0x00ff8414).l
; XREF OUT: READ_WRITE to 00ff8414
0001CBCE  02 39 00 EF 00 FF 84 14                          andi.b #-0x11,(0x00ff8414).l
; XREF OUT: READ_WRITE to 00ff84ed
0001CBD6  00 13 00 01                                      ori.b #0x1,(A3)
; XREF OUT: READ to 0000a3b2
0001CBDA  10 39 00 00 A3 B2                                move.b (0x0000a3b2).l,D0b
; XREF OUT: READ to 0000a3b1
0001CBE0  B0 39 00 00 A3 B1                                cmp.b (0x0000a3b1).l,D0b
; XREF OUT: CONDITIONAL_JUMP to 0001cbfc
0001CBE6  63 14                                            bls.b 0x0001cbfc
; XREF OUT: READ to 0000a3b2
0001CBE8  10 39 00 00 A3 B2                                move.b (0x0000a3b2).l,D0b
; XREF OUT: READ to 0000a3b1
0001CBEE  90 39 00 00 A3 B1                                sub.b (0x0000a3b1).l,D0b
; XREF OUT: WRITE to 00ff84ec
0001CBF4  13 C0 00 FF 84 EC                                move.b D0b,(0x00ff84ec).l
; XREF OUT: UNCONDITIONAL_JUMP to 0001cc02
0001CBFA  60 06                                            bra.b 0x0001cc02
; SYMBOL [DEFAULT Label] Global::LAB_0001cbfc
; XREF IN: CONDITIONAL_JUMP from 0001cbe6
; XREF OUT: WRITE to 00ff84ec
0001CBFC  42 39 00 FF 84 EC                                clr.b (0x00ff84ec).l
; SYMBOL [DEFAULT Label] Global::LAB_0001cc02
; XREF IN: CONDITIONAL_JUMP from 0001cb9e | CONDITIONAL_JUMP from 0001cbb2 | UNCONDITIONAL_JUMP from 0001cbfa
; XREF OUT: READ to 00ff8414
0001CC02  08 39 00 01 00 FF 84 14                          btst.b 0x1,(0x00ff8414).l
; XREF OUT: CONDITIONAL_JUMP to 0001cc10
0001CC0A  66 04                                            bne.b 0x0001cc10
; XREF OUT: READ_WRITE to 00ff84e5
0001CC0C  02 12 00 BF                                      andi.b #-0x41,(A2)
; SYMBOL [DEFAULT Label] Global::LAB_0001cc10
; XREF IN: CONDITIONAL_JUMP from 0001cb36 | UNCONDITIONAL_JUMP from 0001cb6e | CONDITIONAL_JUMP from 0001cb98 | CONDITIONAL_JUMP from 0001cc0a
; XREF OUT: READ to 00ff84e5
0001CC10  08 12 00 07                                      btst.b 0x7,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001cc3e
0001CC14  67 28                                            beq.b 0x0001cc3e
; XREF OUT: READ to 00ff8414
0001CC16  08 39 00 00 00 FF 84 14                          btst.b 0x0,(0x00ff8414).l
; XREF OUT: CONDITIONAL_JUMP to 0001cc26
0001CC1E  66 06                                            bne.b 0x0001cc26
; XREF OUT: READ to 00ff84e5
0001CC20  08 12 00 05                                      btst.b 0x5,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001cc36
0001CC24  66 10                                            bne.b 0x0001cc36
; SYMBOL [DEFAULT Label] Global::LAB_0001cc26
; XREF IN: CONDITIONAL_JUMP from 0001cc1e
; XREF OUT: READ to 00ff8594
0001CC26  08 39 00 05 00 FF 85 94                          btst.b 0x5,(0x00ff8594).l
; XREF OUT: CONDITIONAL_JUMP to 0001cc3e
0001CC2E  66 0E                                            bne.b 0x0001cc3e
; XREF OUT: READ to 00ff84ed
0001CC30  08 13 00 04                                      btst.b 0x4,(A3)
; XREF OUT: CONDITIONAL_JUMP to 0001cc3e
0001CC34  67 08                                            beq.b 0x0001cc3e
; SYMBOL [DEFAULT Label] Global::LAB_0001cc36
; XREF IN: CONDITIONAL_JUMP from 0001cc24
; XREF OUT: READ_WRITE to 00ff84e5
0001CC36  00 12 00 10                                      ori.b #0x10,(A2)
; XREF OUT: READ_WRITE to 00ff84ed
0001CC3A  02 13 00 EF                                      andi.b #-0x11,(A3)
; SYMBOL [DEFAULT Label] Global::LAB_0001cc3e
; XREF IN: CONDITIONAL_JUMP from 0001cc14 | CONDITIONAL_JUMP from 0001cc2e | CONDITIONAL_JUMP from 0001cc34
; XREF OUT: READ to 00ff84e5
0001CC3E  08 12 00 06                                      btst.b 0x6,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001cc4a
0001CC42  66 06                                            bne.b 0x0001cc4a
; XREF OUT: READ to 00ff84e5
0001CC44  08 12 00 07                                      btst.b 0x7,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001cc52
0001CC48  67 08                                            beq.b 0x0001cc52
; SYMBOL [DEFAULT Label] Global::LAB_0001cc4a
; XREF IN: CONDITIONAL_JUMP from 0001cc42
; XREF OUT: READ_WRITE to 00ff84f7
0001CC4A  00 2D 00 10 00 01                                ori.b #0x10,(0x1,A5)
; XREF OUT: UNCONDITIONAL_JUMP to 0001cc58
0001CC50  60 06                                            bra.b 0x0001cc58
; SYMBOL [DEFAULT Label] Global::LAB_0001cc52
; XREF IN: CONDITIONAL_JUMP from 0001cc48
; XREF OUT: READ_WRITE to 00ff84f7
0001CC52  02 2D 00 EF 00 01                                andi.b #-0x11,(0x1,A5)
; SYMBOL [DEFAULT Label] Global::LAB_0001cc58
; XREF IN: UNCONDITIONAL_JUMP from 0001cc50
; XREF OUT: READ to 00ff84e5
0001CC58  08 12 00 04                                      btst.b 0x4,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001cc64
0001CC5C  67 06                                            beq.b 0x0001cc64
; XREF OUT: WRITE to 00ff84e8
0001CC5E  42 39 00 FF 84 E8                                clr.b (0x00ff84e8).l
; SYMBOL [DEFAULT Label] Global::LAB_0001cc64
; XREF IN: CONDITIONAL_JUMP from 0001cc5c
; XREF OUT: READ to 00ff84e5
0001CC64  08 12 00 04                                      btst.b 0x4,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001cc78
0001CC68  66 0E                                            bne.b 0x0001cc78
; XREF OUT: READ to 00ff84e5
0001CC6A  08 12 00 06                                      btst.b 0x6,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001cc78
0001CC6E  66 08                                            bne.b 0x0001cc78
; XREF OUT: WRITE to 00ff84e8
0001CC70  13 FC 00 40 00 FF 84 E8                          move.b #0x40,(0x00ff84e8).l
; SYMBOL [DEFAULT Label] Global::LAB_0001cc78
; XREF IN: CONDITIONAL_JUMP from 0001cc68 | CONDITIONAL_JUMP from 0001cc6e
; XREF OUT: READ to Stack[-0x24]
0001CC78  4C DF 3C 7C                                      movem.l (SP)+,{  D2 D3 D4 D5 D6 A2 A3 A4 A5}
0001CC7C  4E 75                                            rts
; END FUNCTION BODY RANGE 0001c80a activate_RPM_limiter

; FUNCTION 0001cc7e set_Engine_Injection_State BODY [[0001cc7e, 0001cd29]]
; SYMBOL [USER_DEFINED Function] Global::set_Engine_Injection_State
; PLATE: BMS46 catalog label; kind=function; confidence=HIGH_CONFIDENCE; source=BMS46_Q28G_functions_catalog
; XREF IN: UNCONDITIONAL_CALL from 00010b9c
0001CC7E  48 E7 00 38                                      movem.l {  A4 A3 A2},-(SP)
0001CC82  24 7C 00 FF 84 E5                                movea.l #0xff84e5,A2
0001CC88  26 7C 00 FF 84 E7                                movea.l #0xff84e7,A3
0001CC8E  28 7C 00 FF 84 E8                                movea.l #0xff84e8,A4
; XREF OUT: READ to 00ff84e5
0001CC94  08 12 00 06                                      btst.b 0x6,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001cd20
0001CC98  67 00 00 86                                      beq.w 0x0001cd20
; XREF OUT: READ to 00ff849b
0001CC9C  10 39 00 FF 84 9B                                move.b (0x00ff849b).l,D0b
; XREF OUT: READ to 0000a3aa
0001CCA2  B0 39 00 00 A3 AA                                cmp.b (0x0000a3aa).l,D0b
; XREF OUT: CONDITIONAL_JUMP to 0001ccc8
0001CCA8  62 1E                                            bhi.b 0x0001ccc8
; XREF OUT: READ to 00ff8358
0001CCAA  10 39 00 FF 83 58                                move.b (0x00ff8358).l,D0b
; XREF OUT: READ to 0000a3a9
0001CCB0  B0 39 00 00 A3 A9                                cmp.b (0x0000a3a9).l,D0b
; XREF OUT: CONDITIONAL_JUMP to 0001ccc2
0001CCB6  63 0A                                            bls.b 0x0001ccc2
; XREF OUT: READ to 00ff8498
0001CCB8  08 39 00 00 00 FF 84 98                          btst.b 0x0,(0x00ff8498).l
; XREF OUT: CONDITIONAL_JUMP to 0001ccc8
0001CCC0  66 06                                            bne.b 0x0001ccc8
; SYMBOL [DEFAULT Label] Global::LAB_0001ccc2
; XREF IN: CONDITIONAL_JUMP from 0001ccb6
; XREF OUT: READ to 00ff84e5
0001CCC2  08 12 00 03                                      btst.b 0x3,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001ccfe
0001CCC6  67 36                                            beq.b 0x0001ccfe
; SYMBOL [DEFAULT Label] Global::LAB_0001ccc8
; XREF IN: CONDITIONAL_JUMP from 0001cca8 | CONDITIONAL_JUMP from 0001ccc0
; XREF OUT: READ_WRITE to 00ff84e5
0001CCC8  00 12 00 08                                      ori.b #0x8,(A2)
; XREF OUT: DATA to 0000a3ba
0001CCCC  48 79 00 00 A3 BA                                pea (0xa3ba).l
; XREF OUT: UNCONDITIONAL_CALL to 00015b3c
0001CCD2  4E B9 00 01 5B 3C                                jsr 0x00015b3c.l
0001CCD8  58 8F                                            addq.l #0x4,SP
; XREF OUT: WRITE to 00ff84e8
0001CCDA  18 80                                            move.b D0b,(A4)
; XREF OUT: READ to 00ff84e7
0001CCDC  0C 13 00 FF                                      cmpi.b #-0x1,(A3)
; XREF OUT: CONDITIONAL_JUMP to 0001cd24
0001CCE0  67 42                                            beq.b 0x0001cd24
; XREF OUT: READ_WRITE to 00ff84e7
0001CCE2  52 13                                            addq.b #0x1,(A3)
; XREF OUT: READ to 00ff84e7
0001CCE4  10 13                                            move.b (A3),D0b
; XREF OUT: READ to 0000a3ac
0001CCE6  B0 39 00 00 A3 AC                                cmp.b (0x0000a3ac).l,D0b
; SYMBOL [DEFAULT Label] Global::LAB_0001ccec
; XREF IN: UNCONDITIONAL_JUMP from 0001cd1e
; XREF OUT: CONDITIONAL_JUMP to 0001cd24
0001CCEC  63 36                                            bls.b 0x0001cd24
; XREF OUT: READ to 00ff84e5
0001CCEE  08 12 00 06                                      btst.b 0x6,(A2)
; XREF OUT: CONDITIONAL_JUMP to 0001cd24
0001CCF2  67 30                                            beq.b 0x0001cd24
; XREF OUT: READ_WRITE to 00ff84e5
0001CCF4  02 12 00 BF                                      andi.b #-0x41,(A2)
; XREF OUT: READ to Stack[-0xc]
0001CCF8  4C DF 1C 00                                      movem.l (SP)+,{  A2 A3 A4}
0001CCFC  4E 75                                            rts
; SYMBOL [DEFAULT Label] Global::LAB_0001ccfe
; XREF IN: CONDITIONAL_JUMP from 0001ccc6
; XREF OUT: DATA to 0000a3e4
0001CCFE  48 79 00 00 A3 E4                                pea (0xa3e4).l
; XREF OUT: UNCONDITIONAL_CALL to 00015b3c
0001CD04  4E B9 00 01 5B 3C                                jsr 0x00015b3c.l
0001CD0A  58 8F                                            addq.l #0x4,SP
; XREF OUT: WRITE to 00ff84e8
0001CD0C  18 80                                            move.b D0b,(A4)
; XREF OUT: READ to 00ff84e7
0001CD0E  0C 13 00 FF                                      cmpi.b #-0x1,(A3)
; XREF OUT: CONDITIONAL_JUMP to 0001cd24
0001CD12  67 10                                            beq.b 0x0001cd24
; XREF OUT: READ_WRITE to 00ff84e7
0001CD14  52 13                                            addq.b #0x1,(A3)
; XREF OUT: READ to 00ff84e7
0001CD16  10 13                                            move.b (A3),D0b
; XREF OUT: READ to 0000a3ab
0001CD18  B0 39 00 00 A3 AB                                cmp.b (0x0000a3ab).l,D0b
; XREF OUT: UNCONDITIONAL_JUMP to 0001ccec
0001CD1E  60 CC                                            bra.b 0x0001ccec
; SYMBOL [DEFAULT Label] Global::LAB_0001cd20
; XREF IN: CONDITIONAL_JUMP from 0001cc98
; XREF OUT: READ_WRITE to 00ff84e5
0001CD20  02 12 00 F7                                      andi.b #-0x9,(A2)
; SYMBOL [DEFAULT Label] Global::LAB_0001cd24
; XREF IN: CONDITIONAL_JUMP from 0001cce0 | CONDITIONAL_JUMP from 0001ccec | CONDITIONAL_JUMP from 0001ccf2 | CONDITIONAL_JUMP from 0001cd12
; XREF OUT: READ to Stack[-0xc]
0001CD24  4C DF 1C 00                                      movem.l (SP)+,{  A2 A3 A4}
0001CD28  4E 75                                            rts
; END FUNCTION BODY RANGE 0001cc7e set_Engine_Injection_State

; FUNCTION 0001c346 PROVISIONAL_CAL_CONSUMER_01C346 BODY [[0001c346, 0001c625]]
; SYMBOL [USER_DEFINED Function] Global::PROVISIONAL_CAL_CONSUMER_01C346
; PRE: [BMS46_FUEL_TRANSITION_ROLE_V1]
; [CONFIDENCE: HIGH]
; [SOURCE: Q28G native; fuel_transition evidence and independent scoped oracles]
; [EVIDENCE: Native ordered fixed-point chain from FF8382 and ROM938C, conditional RAM multipliers and signed trim, common inhibit masks, u16 saturation, shared curve9422/linear9392 conversion, per-index Q7/Q14 factors, four calls to 1A250 and final 1A05E. 1216 complete native cases compare all 6400 RAM bytes, 768 MMIO bytes, output call order and saved state. P2AG exact complete instruction bytes match set_Engine_Injection.]
; [NOTES: NAME_ORIGIN = INFERRED; proposed calculate_main_fuel_quantity_and_update_tpu6_to9. HIGH software role, inferred name. Physical fuel/load/time units and four logical-index to physical-cylinder mapping remain unverified. Modulo32 multiplication happens before each logical shift; boundary/random probes are not proof of valid engine operating states. Stock ROM gate-disabled branches have static evidence only.]
; PLATE: BMS46 catalog label; kind=function; confidence=HIGH_CONFIDENCE; source=BMS46_Q28G_functions_catalog
; XREF IN: UNCONDITIONAL_CALL from 00010bf8
0001C346  48 E7 3C 3C                                      movem.l {  A5 A4 A3 A2 D5 D4 D3 D2},-(SP)
0001C34A  74 00                                            moveq #0x0,D2
; XREF OUT: READ to 0000938c
0001C34C  14 39 00 00 93 8C                                move.b (0x0000938c).l,D2b
; XREF OUT: READ to 00ff8382
0001C352  C4 F9 00 FF 83 82                                mulu.w (0x00ff8382).l,D2
0001C358  EE 82                                            asr.l #0x7,D2
0001C35A  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff84ce
0001C35C  10 39 00 FF 84 CE                                move.b (0x00ff84ce).l,D0b
0001C362  4C 02 00 00                                      mulu.l D2,D0
0001C366  EE 88                                            lsr.l #0x7,D0
0001C368  24 00                                            move.l D0,D2
; XREF OUT: READ to 00ff84a2
0001C36A  4A 39 00 FF 84 A2                                tst.b (0x00ff84a2).l
; XREF OUT: CONDITIONAL_JUMP to 0001c382
0001C370  66 10                                            bne.b 0x0001c382
0001C372  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff84b0
0001C374  10 39 00 FF 84 B0                                move.b (0x00ff84b0).l,D0b
0001C37A  4C 02 00 00                                      mulu.l D2,D0
0001C37E  EE 88                                            lsr.l #0x7,D0
; XREF OUT: UNCONDITIONAL_JUMP to 0001c390
0001C380  60 0E                                            bra.b 0x0001c390
; SYMBOL [DEFAULT Label] Global::LAB_0001c382
; XREF IN: CONDITIONAL_JUMP from 0001c370
0001C382  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff84a4
0001C384  30 39 00 FF 84 A4                                move.w (0x00ff84a4).l,D0w
0001C38A  4C 02 00 00                                      mulu.l D2,D0
0001C38E  E0 88                                            lsr.l #0x8,D0
; SYMBOL [DEFAULT Label] Global::LAB_0001c390
; XREF IN: UNCONDITIONAL_JUMP from 0001c380
0001C390  24 00                                            move.l D0,D2
; XREF OUT: READ to 00ff847c
0001C392  08 39 00 00 00 FF 84 7C                          btst.b 0x0,(0x00ff847c).l
; XREF OUT: CONDITIONAL_JUMP to 0001c3ac
0001C39A  67 10                                            beq.b 0x0001c3ac
0001C39C  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff847a
0001C39E  30 39 00 FF 84 7A                                move.w (0x00ff847a).l,D0w
0001C3A4  4C 02 00 00                                      mulu.l D2,D0
0001C3A8  E0 88                                            lsr.l #0x8,D0
0001C3AA  24 00                                            move.l D0,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001c3ac
; XREF IN: CONDITIONAL_JUMP from 0001c39a
; XREF OUT: READ to 00ff8926
0001C3AC  08 39 00 00 00 FF 89 26                          btst.b 0x0,(0x00ff8926).l
; XREF OUT: CONDITIONAL_JUMP to 0001c3c0
0001C3B4  66 0A                                            bne.b 0x0001c3c0
; XREF OUT: READ to 00ff8926
0001C3B6  08 39 00 05 00 FF 89 26                          btst.b 0x5,(0x00ff8926).l
; XREF OUT: CONDITIONAL_JUMP to 0001c3d0
0001C3BE  67 10                                            beq.b 0x0001c3d0
; SYMBOL [DEFAULT Label] Global::LAB_0001c3c0
; XREF IN: CONDITIONAL_JUMP from 0001c3b4
0001C3C0  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff8928
0001C3C2  10 39 00 FF 89 28                                move.b (0x00ff8928).l,D0b
0001C3C8  4C 02 00 00                                      mulu.l D2,D0
0001C3CC  EE 88                                            lsr.l #0x7,D0
0001C3CE  24 00                                            move.l D0,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001c3d0
; XREF IN: CONDITIONAL_JUMP from 0001c3be
; XREF OUT: READ to 00ff9804
0001C3D0  08 39 00 00 00 FF 98 04                          btst.b 0x0,(0x00ff9804).l
; XREF OUT: CONDITIONAL_JUMP to 0001c3ea
0001C3D8  67 10                                            beq.b 0x0001c3ea
0001C3DA  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff84be
0001C3DC  30 39 00 FF 84 BE                                move.w (0x00ff84be).l,D0w
0001C3E2  4C 02 00 00                                      mulu.l D2,D0
0001C3E6  E0 88                                            lsr.l #0x8,D0
0001C3E8  24 00                                            move.l D0,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001c3ea
; XREF IN: CONDITIONAL_JUMP from 0001c3d8
; XREF OUT: READ to 000085c4
0001C3EA  4A 39 00 00 85 C4                                tst.b (0x000085c4).l
; XREF OUT: CONDITIONAL_JUMP to 0001c404
0001C3F0  67 12                                            beq.b 0x0001c404
0001C3F2  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff8500
0001C3F4  30 39 00 FF 85 00                                move.w (0x00ff8500).l,D0w
0001C3FA  4C 02 00 00                                      mulu.l D2,D0
0001C3FE  72 0F                                            moveq #0xf,D1
0001C400  E2 A8                                            lsr.l D1,D0
0001C402  24 00                                            move.l D0,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001c404
; XREF IN: CONDITIONAL_JUMP from 0001c3f0
; XREF OUT: READ to 000085c5
0001C404  08 39 00 00 00 00 85 C5                          btst.b 0x0,(0x000085c5).l
; XREF OUT: CONDITIONAL_JUMP to 0001c420
0001C40C  67 12                                            beq.b 0x0001c420
0001C40E  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff97f0
0001C410  30 39 00 FF 97 F0                                move.w (0x00ff97f0).l,D0w
0001C416  4C 02 00 00                                      mulu.l D2,D0
0001C41A  72 0F                                            moveq #0xf,D1
0001C41C  E2 A8                                            lsr.l D1,D0
0001C41E  24 00                                            move.l D0,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001c420
; XREF IN: CONDITIONAL_JUMP from 0001c40c
; XREF OUT: READ to 000085cc
0001C420  4A 39 00 00 85 CC                                tst.b (0x000085cc).l
; XREF OUT: CONDITIONAL_JUMP to 0001c438
0001C426  67 10                                            beq.b 0x0001c438
0001C428  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff884a
0001C42A  30 39 00 FF 88 4A                                move.w (0x00ff884a).l,D0w
0001C430  4C 02 00 00                                      mulu.l D2,D0
0001C434  E0 88                                            lsr.l #0x8,D0
0001C436  24 00                                            move.l D0,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001c438
; XREF IN: CONDITIONAL_JUMP from 0001c426
; XREF OUT: READ to 000085cf
0001C438  4A 39 00 00 85 CF                                tst.b (0x000085cf).l
; XREF OUT: CONDITIONAL_JUMP to 0001c45c
0001C43E  67 1C                                            beq.b 0x0001c45c
; XREF OUT: READ to 00ff96a4
0001C440  20 39 00 FF 96 A4                                move.l (0x00ff96a4).l,D0
0001C446  02 80 00 1A 20 FF                                andi.l #0x1a20ff,D0
; XREF OUT: CONDITIONAL_JUMP to 0001c46e
0001C44C  66 20                                            bne.b 0x0001c46e
; XREF OUT: READ to 00ff96a8
0001C44E  20 39 00 FF 96 A8                                move.l (0x00ff96a8).l,D0
0001C454  02 80 1F 81 E0 03                                andi.l #0x1f81e003,D0
; XREF OUT: CONDITIONAL_JUMP to 0001c46e
0001C45A  66 12                                            bne.b 0x0001c46e
; SYMBOL [DEFAULT Label] Global::LAB_0001c45c
; XREF IN: CONDITIONAL_JUMP from 0001c43e
0001C45C  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff853e
0001C45E  30 39 00 FF 85 3E                                move.w (0x00ff853e).l,D0w
0001C464  4C 02 00 00                                      mulu.l D2,D0
0001C468  72 0F                                            moveq #0xf,D1
0001C46A  E2 A8                                            lsr.l D1,D0
0001C46C  24 00                                            move.l D0,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001c46e
; XREF IN: CONDITIONAL_JUMP from 0001c44c | CONDITIONAL_JUMP from 0001c45a
; XREF OUT: READ to 000085c5
0001C46E  08 39 00 01 00 00 85 C5                          btst.b 0x1,(0x000085c5).l
; XREF OUT: CONDITIONAL_JUMP to 0001c494
0001C476  67 1C                                            beq.b 0x0001c494
; XREF OUT: READ to 00ff8514
0001C478  36 39 00 FF 85 14                                move.w (0x00ff8514).l,D3w
; XREF OUT: CONDITIONAL_JUMP to 0001c482
0001C47E  6C 02                                            bge.b 0x0001c482
0001C480  44 43                                            neg.w D3w
; SYMBOL [DEFAULT Label] Global::LAB_0001c482
; XREF IN: CONDITIONAL_JUMP from 0001c47e
0001C482  30 03                                            move.w D3w,D0w
0001C484  48 C0                                            ext.l D0
0001C486  B4 80                                            cmp.l D0,D2
; XREF OUT: CONDITIONAL_JUMP to 0001c494
0001C488  63 0A                                            bls.b 0x0001c494
; XREF OUT: READ to 00ff8514
0001C48A  30 39 00 FF 85 14                                move.w (0x00ff8514).l,D0w
0001C490  48 C0                                            ext.l D0
0001C492  D4 80                                            add.l D0,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001c494
; XREF IN: CONDITIONAL_JUMP from 0001c476 | CONDITIONAL_JUMP from 0001c488
; XREF OUT: READ to 00ff84e5
0001C494  08 39 00 02 00 FF 84 E5                          btst.b 0x2,(0x00ff84e5).l
; XREF OUT: CONDITIONAL_JUMP to 0001c4ac
0001C49C  67 0E                                            beq.b 0x0001c4ac
0001C49E  74 00                                            moveq #0x0,D2
0001C4A0  48 78 00 02                                      pea (0x2).w
; XREF OUT: UNCONDITIONAL_CALL to 00019992
0001C4A4  4E B9 00 01 99 92                                jsr 0x00019992.l
; XREF OUT: UNCONDITIONAL_JUMP to 0001c4b6
0001C4AA  60 0A                                            bra.b 0x0001c4b6
; SYMBOL [DEFAULT Label] Global::LAB_0001c4ac
; XREF IN: CONDITIONAL_JUMP from 0001c49c
0001C4AC  48 78 00 02                                      pea (0x2).w
; XREF OUT: UNCONDITIONAL_CALL to 00019a1c
0001C4B0  4E B9 00 01 9A 1C                                jsr 0x00019a1c.l
; SYMBOL [DEFAULT Label] Global::LAB_0001c4b6
; XREF IN: UNCONDITIONAL_JUMP from 0001c4aa
0001C4B6  58 8F                                            addq.l #0x4,SP
; XREF OUT: READ to 00ff84ef
0001C4B8  4A 39 00 FF 84 EF                                tst.b (0x00ff84ef).l
; XREF OUT: CONDITIONAL_JUMP to 0001c4dc
0001C4BE  67 1C                                            beq.b 0x0001c4dc
0001C4C0  48 78 00 04                                      pea (0x4).w
; XREF OUT: UNCONDITIONAL_CALL to 00019a1c
0001C4C4  4E B9 00 01 9A 1C                                jsr 0x00019a1c.l
0001C4CA  58 8F                                            addq.l #0x4,SP
0001C4CC  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff84ef
0001C4CE  10 39 00 FF 84 EF                                move.b (0x00ff84ef).l,D0b
0001C4D4  4C 02 00 00                                      mulu.l D2,D0
0001C4D8  EE 88                                            lsr.l #0x7,D0
0001C4DA  24 00                                            move.l D0,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001c4dc
; XREF IN: CONDITIONAL_JUMP from 0001c4be
; XREF OUT: READ to 000085c9
0001C4DC  4A 39 00 00 85 C9                                tst.b (0x000085c9).l
; XREF OUT: CONDITIONAL_JUMP to 0001c518
0001C4E2  67 34                                            beq.b 0x0001c518
; XREF OUT: READ to 00ff84e8
0001C4E4  4A 39 00 FF 84 E8                                tst.b (0x00ff84e8).l
; XREF OUT: CONDITIONAL_JUMP to 0001c4fc
0001C4EA  66 10                                            bne.b 0x0001c4fc
0001C4EC  74 00                                            moveq #0x0,D2
0001C4EE  48 78 00 01                                      pea (0x1).w
; XREF OUT: UNCONDITIONAL_CALL to 00019992
0001C4F2  4E B9 00 01 99 92                                jsr 0x00019992.l
0001C4F8  58 8F                                            addq.l #0x4,SP
; XREF OUT: UNCONDITIONAL_JUMP to 0001c518
0001C4FA  60 1C                                            bra.b 0x0001c518
; SYMBOL [DEFAULT Label] Global::LAB_0001c4fc
; XREF IN: CONDITIONAL_JUMP from 0001c4ea
0001C4FC  48 78 00 01                                      pea (0x1).w
; XREF OUT: UNCONDITIONAL_CALL to 00019a1c
0001C500  4E B9 00 01 9A 1C                                jsr 0x00019a1c.l
0001C506  58 8F                                            addq.l #0x4,SP
0001C508  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff84e8
0001C50A  10 39 00 FF 84 E8                                move.b (0x00ff84e8).l,D0b
0001C510  4C 02 00 00                                      mulu.l D2,D0
0001C514  EC 88                                            lsr.l #0x6,D0
0001C516  24 00                                            move.l D0,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001c518
; XREF IN: CONDITIONAL_JUMP from 0001c4e2 | UNCONDITIONAL_JUMP from 0001c4fa
0001C518  0C 82 00 00 FF FF                                cmpi.l #0xffff,D2
; XREF OUT: CONDITIONAL_JUMP to 0001c526
0001C51E  63 06                                            bls.b 0x0001c526
0001C520  24 3C 00 00 FF FF                                move.l #0xffff,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001c526
; XREF IN: CONDITIONAL_JUMP from 0001c51e
0001C526  4A 82                                            tst.l D2
; XREF OUT: CONDITIONAL_JUMP to 0001c532
0001C528  66 08                                            bne.b 0x0001c532
; XREF OUT: WRITE to 00ff84cc
0001C52A  42 79 00 FF 84 CC                                clr.w (0x00ff84cc).l
; XREF OUT: UNCONDITIONAL_JUMP to 0001c538
0001C530  60 06                                            bra.b 0x0001c538
; SYMBOL [DEFAULT Label] Global::LAB_0001c532
; XREF IN: CONDITIONAL_JUMP from 0001c528
; XREF OUT: WRITE to 00ff84cc
0001C532  33 C2 00 FF 84 CC                                move.w D2w,(0x00ff84cc).l
; SYMBOL [DEFAULT Label] Global::LAB_0001c538
; XREF IN: UNCONDITIONAL_JUMP from 0001c530
; XREF OUT: READ to 00ff84cc | WRITE to 00ff84da
0001C538  33 F9 00 FF 84 CC 00 FF 84 DA                    move.w (0x00ff84cc).l,(0x00ff84da).l
0001C542  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 0000942b
0001C544  10 39 00 00 94 2B                                move.b (0x0000942b).l,D0b
0001C54A  20 7C 00 00 94 2A                                movea.l #0x942a,A0
; XREF OUT: READ to 0000943e
0001C550  30 30 02 00                                      move.w (0x0,A0,D0w*0x2),D0w
; XREF OUT: READ to 00ff84da
0001C554  B0 79 00 FF 84 DA                                cmp.w (0x00ff84da).l,D0w
; XREF OUT: CONDITIONAL_JUMP to 0001c56c
0001C55A  63 10                                            bls.b 0x0001c56c
; XREF OUT: DATA to 00009422
0001C55C  48 79 00 00 94 22                                pea (0x9422).l
; XREF OUT: UNCONDITIONAL_CALL to 00015abc
0001C562  4E B9 00 01 5A BC                                jsr 0x00015abc.l
0001C568  58 8F                                            addq.l #0x4,SP
; XREF OUT: UNCONDITIONAL_JUMP to 0001c582
0001C56A  60 16                                            bra.b 0x0001c582
; SYMBOL [DEFAULT Label] Global::LAB_0001c56c
; XREF IN: CONDITIONAL_JUMP from 0001c55a
; XREF OUT: READ to 00ff84da
0001C56C  30 39 00 FF 84 DA                                move.w (0x00ff84da).l,D0w
; XREF OUT: READ to 00009392
0001C572  C0 F9 00 00 93 92                                mulu.w (0x00009392).l,D0
0001C578  72 0F                                            moveq #0xf,D1
0001C57A  E2 A0                                            asr.l D1,D0
; XREF OUT: WRITE to 00ff84ca
0001C57C  33 C0 00 FF 84 CA                                move.w D0w,(0x00ff84ca).l
; SYMBOL [DEFAULT Label] Global::LAB_0001c582
; XREF IN: UNCONDITIONAL_JUMP from 0001c56a
0001C582  76 03                                            moveq #0x3,D3
0001C584  2A 7C 00 01 4B 81                                movea.l #0x14b81,A5
0001C58A  28 7C 00 FF 84 D8                                movea.l #0xff84d8,A4
0001C590  26 7C 00 FF 85 B6                                movea.l #0xff85b6,A3
0001C596  24 7C 00 FF 83 C7                                movea.l #0xff83c7,A2
0001C59C  2A 3C 00 00 FF FF                                move.l #0xffff,D5
; SYMBOL [DEFAULT Label] Global::LAB_0001c5a2
; XREF IN: CONDITIONAL_JUMP from 0001c618
0001C5A2  74 00                                            moveq #0x0,D2
; XREF OUT: READ to 00ff84ca
0001C5A4  34 39 00 FF 84 CA                                move.w (0x00ff84ca).l,D2w
; XREF OUT: READ to 00ff84ef
0001C5AA  4A 39 00 FF 84 EF                                tst.b (0x00ff84ef).l
; XREF OUT: CONDITIONAL_JUMP to 0001c5ce
0001C5B0  66 1C                                            bne.b 0x0001c5ce
0001C5B2  0C 03 00 01                                      cmpi.b #0x1,D3b
; XREF OUT: CONDITIONAL_JUMP to 0001c5be
0001C5B6  67 06                                            beq.b 0x0001c5be
0001C5B8  0C 03 00 02                                      cmpi.b #0x2,D3b
; XREF OUT: CONDITIONAL_JUMP to 0001c5ce
0001C5BC  66 10                                            bne.b 0x0001c5ce
; SYMBOL [DEFAULT Label] Global::LAB_0001c5be
; XREF IN: CONDITIONAL_JUMP from 0001c5b6
0001C5BE  74 00                                            moveq #0x0,D2
; XREF OUT: DATA to Stack[-0x24]
0001C5C0  2F 03                                            move.l D3,-(SP)
0001C5C2  48 78 00 04                                      pea (0x4).w
; XREF OUT: UNCONDITIONAL_CALL to 000199b0
0001C5C6  4E B9 00 01 99 B0                                jsr 0x000199b0.l
0001C5CC  50 8F                                            addq.l #0x8,SP
; SYMBOL [DEFAULT Label] Global::LAB_0001c5ce
; XREF IN: CONDITIONAL_JUMP from 0001c5b0 | CONDITIONAL_JUMP from 0001c5bc
0001C5CE  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff83c7 | READ to 00ff83c6
0001C5D0  10 12                                            move.b (A2),D0b
0001C5D2  4C 02 00 00                                      mulu.l D2,D0
0001C5D6  EE 88                                            lsr.l #0x7,D0
0001C5D8  24 00                                            move.l D0,D2
; XREF OUT: READ to 000085ca
0001C5DA  4A 39 00 00 85 CA                                tst.b (0x000085ca).l
; XREF OUT: CONDITIONAL_JUMP to 0001c5f0
0001C5E0  67 0E                                            beq.b 0x0001c5f0
0001C5E2  70 00                                            moveq #0x0,D0
; XREF OUT: READ to 00ff85b6 | READ to 00ff85b4
0001C5E4  30 13                                            move.w (A3),D0w
0001C5E6  4C 02 00 00                                      mulu.l D2,D0
0001C5EA  72 0E                                            moveq #0xe,D1
0001C5EC  E2 A8                                            lsr.l D1,D0
0001C5EE  24 00                                            move.l D0,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001c5f0
; XREF IN: CONDITIONAL_JUMP from 0001c5e0
0001C5F0  B4 85                                            cmp.l D5,D2
; XREF OUT: CONDITIONAL_JUMP to 0001c5fa
0001C5F2  63 06                                            bls.b 0x0001c5fa
0001C5F4  24 3C 00 00 FF FF                                move.l #0xffff,D2
; SYMBOL [DEFAULT Label] Global::LAB_0001c5fa
; XREF IN: CONDITIONAL_JUMP from 0001c5f2
; XREF OUT: WRITE to 00ff84d8 | WRITE to 00ff84d6
0001C5FA  38 82                                            move.w D2w,(A4)
; XREF OUT: READ to 00014b81 | READ to 00014b80
0001C5FC  18 15                                            move.b (A5),D4b
0001C5FE  5C 04                                            addq.b #0x6,D4b
; XREF OUT: DATA to Stack[-0x24]
0001C600  2F 04                                            move.l D4,-(SP)
; XREF OUT: DATA to Stack[-0x28]
0001C602  2F 02                                            move.l D2,-(SP)
; XREF OUT: UNCONDITIONAL_CALL to 0001a250
0001C604  4E B9 00 01 A2 50                                jsr 0x0001a250.l
0001C60A  50 8F                                            addq.l #0x8,SP
0001C60C  53 8A                                            subq.l #0x1,A2
0001C60E  55 8B                                            subq.l #0x2,A3
0001C610  55 8C                                            subq.l #0x2,A4
0001C612  53 8D                                            subq.l #0x1,A5
0001C614  53 03                                            subq.b #0x1,D3b
0001C616  4A 03                                            tst.b D3b
; XREF OUT: CONDITIONAL_JUMP to 0001c5a2
0001C618  6C 88                                            bge.b 0x0001c5a2
; XREF OUT: UNCONDITIONAL_CALL to 0001a05e
0001C61A  4E B9 00 01 A0 5E                                jsr 0x0001a05e.l
; XREF OUT: READ to Stack[-0x20]
0001C620  4C DF 3C 3C                                      movem.l (SP)+,{  D2 D3 D4 D5 A2 A3 A4 A5}
0001C624  4E 75                                            rts
; END FUNCTION BODY RANGE 0001c346 PROVISIONAL_CAL_CONSUMER_01C346

; FUNCTION 000126a8 lookup_and_call_CallbackEntry2b BODY [[000126a8, 0001276b]]
; SYMBOL [USER_DEFINED Function] Global::lookup_and_call_CallbackEntry2b
; PLATE: BMS46 catalog label; kind=function; confidence=HIGH_CONFIDENCE; source=BMS46_Q28G_functions_catalog
; XREF IN: UNCONDITIONAL_CALL from 00012666
000126A8  48 E7 30 3C                                      movem.l {  A5 A4 A3 A2 D3 D2},-(SP)
000126AC  26 7C 00 FF 89 9C                                movea.l #0xff899c,A3
000126B2  28 7C 00 01 52 0E                                movea.l #0x1520e,A4
000126B8  2A 7C 00 FF 89 98                                movea.l #0xff8998,A5
; XREF OUT: WRITE to 00ff89a0
000126BE  42 39 00 FF 89 A0                                clr.b (0x00ff89a0).l
; XREF OUT: READ to 00ff8996
000126C4  4A 39 00 FF 89 96                                tst.b (0x00ff8996).l
; XREF OUT: CONDITIONAL_JUMP to 000126da
000126CA  66 0E                                            bne.b 0x000126da
; SYMBOL [DEFAULT Label] Global::LAB_000126cc
; XREF IN: CONDITIONAL_JUMP from 0001271e | CONDITIONAL_JUMP from 00012744 | UNCONDITIONAL_JUMP from 00012752
; XREF OUT: READ to 00ff899c
000126CC  20 53                                            movea.l (A3),A0
000126CE  11 7C 00 A2 00 02                                move.b #-0x5e,(0x2,A0)
; XREF OUT: READ to Stack[-0x18]
000126D4  4C DF 3C 0C                                      movem.l (SP)+,{  D2 D3 A2 A3 A4 A5}
000126D8  4E 75                                            rts
; SYMBOL [DEFAULT Label] Global::LAB_000126da
; XREF IN: CONDITIONAL_JUMP from 000126ca
000126DA  42 42                                            clr.w D2w
; XREF OUT: READ to 00ff8998
000126DC  20 55                                            movea.l (A5),A0
000126DE  16 28 00 02                                      move.b (0x2,A0),D3b
000126E2  24 4C                                            movea.l A4,A2
; SYMBOL [DEFAULT Label] Global::LAB_000126e4
; XREF IN: CONDITIONAL_JUMP from 000126f0
; XREF OUT: READ to 0001520e | READ to 00015214
000126E4  B6 12                                            cmp.b (A2),D3b
; XREF OUT: CONDITIONAL_JUMP to 000126f2
000126E6  67 0A                                            beq.b 0x000126f2
000126E8  5C 8A                                            addq.l #0x6,A2
000126EA  52 42                                            addq.w #0x1,D2w
000126EC  0C 42 00 1B                                      cmpi.w #0x1b,D2w
; XREF OUT: CONDITIONAL_JUMP to 000126e4
000126F0  65 F2                                            bcs.b 0x000126e4
; SYMBOL [DEFAULT Label] Global::LAB_000126f2
; XREF IN: CONDITIONAL_JUMP from 000126e6
000126F2  0C 42 00 1B                                      cmpi.w #0x1b,D2w
; XREF OUT: CONDITIONAL_JUMP to 00012706
000126F6  65 0E                                            bcs.b 0x00012706
; XREF OUT: READ to 00ff899c
000126F8  20 53                                            movea.l (A3),A0
000126FA  11 7C 00 FF 00 02                                move.b #-0x1,(0x2,A0)
; XREF OUT: READ to Stack[-0x18]
00012700  4C DF 3C 0C                                      movem.l (SP)+,{  D2 D3 A2 A3 A4 A5}
00012704  4E 75                                            rts
; SYMBOL [DEFAULT Label] Global::LAB_00012706
; XREF IN: CONDITIONAL_JUMP from 000126f6
00012706  30 02                                            move.w D2w,D0w
00012708  48 C0                                            ext.l D0
0001270A  22 00                                            move.l D0,D1
0001270C  D0 80                                            add.l D0,D0
0001270E  D0 81                                            add.l D1,D0
; XREF OUT: READ to 0001521b
00012710  4A 34 0A 01                                      tst.b (0x1,A4,D0*0x2)
; XREF OUT: CONDITIONAL_JUMP to 00012720
00012714  66 0A                                            bne.b 0x00012720
; XREF OUT: READ to 00ff8997
00012716  0C 39 00 01 00 FF 89 97                          cmpi.b #0x1,(0x00ff8997).l
; XREF OUT: CONDITIONAL_JUMP to 000126cc
0001271E  67 AC                                            beq.b 0x000126cc
; SYMBOL [DEFAULT Label] Global::LAB_00012720
; XREF IN: CONDITIONAL_JUMP from 00012714
; XREF OUT: WRITE to 00ff89a2
00012720  13 FC 00 01 00 FF 89 A2                          move.b #0x1,(0x00ff89a2).l
; XREF OUT: READ to 00ff8a34
00012728  08 39 00 01 00 FF 8A 34                          btst.b 0x1,(0x00ff8a34).l
; XREF OUT: CONDITIONAL_JUMP to 00012756
00012730  67 24                                            beq.b 0x00012756
; XREF OUT: READ to 00ff8998
00012732  20 55                                            movea.l (A5),A0
00012734  0C 28 00 90 00 02                                cmpi.b #-0x70,(0x2,A0)
; XREF OUT: CONDITIONAL_JUMP to 00012756
0001273A  67 1A                                            beq.b 0x00012756
; XREF OUT: READ to 00ff8a35
0001273C  08 39 00 05 00 FF 8A 35                          btst.b 0x5,(0x00ff8a35).l
; XREF OUT: CONDITIONAL_JUMP to 000126cc
00012744  67 86                                            beq.b 0x000126cc
; XREF OUT: UNCONDITIONAL_CALL to 00013022
00012746  4E B9 00 01 30 22                                jsr 0x00013022.l
; XREF OUT: UNCONDITIONAL_CALL to 00012fd4
0001274C  4E B9 00 01 2F D4                                jsr 0x00012fd4.l
; XREF OUT: UNCONDITIONAL_JUMP to 000126cc
00012752  60 00 FF 78                                      bra.w 0x000126cc
; SYMBOL [DEFAULT Label] Global::LAB_00012756
; XREF IN: CONDITIONAL_JUMP from 00012730 | CONDITIONAL_JUMP from 0001273a
00012756  30 02                                            move.w D2w,D0w
00012758  48 C0                                            ext.l D0
0001275A  22 00                                            move.l D0,D1
0001275C  D0 80                                            add.l D0,D0
0001275E  D0 81                                            add.l D1,D0
; XREF OUT: READ to 0001521c
00012760  20 74 0A 02                                      movea.l (0x2,A4,D0*0x2),A0
; XREF OUT: COMPUTED_CALL to 00012b36
00012764  4E 90                                            jsr (A0)
; XREF OUT: READ to Stack[-0x18]
00012766  4C DF 3C 0C                                      movem.l (SP)+,{  D2 D3 A2 A3 A4 A5}
0001276A  4E 75                                            rts
; END FUNCTION BODY RANGE 000126a8 lookup_and_call_CallbackEntry2b

; FUNCTION 0002df0a read_Lambda_adjustment BODY [[0002df0a, 0002df5f]]
; SYMBOL [USER_DEFINED Function] Global::read_Lambda_adjustment
; PLATE: BMS46 catalog label; kind=function; confidence=HIGH_CONFIDENCE; source=BMS46_Q28G_functions_catalog
; XREF OUT: DATA to Stack[-0x4]
0002DF0A  2F 0A                                            move.l A2,-(SP)
0002DF0C  24 7C 00 FF 89 9C                                movea.l #0xff899c,A2
0002DF12  22 7C 00 FF 89 A0                                movea.l #0xff89a0,A1
; XREF OUT: READ to 00ff8998
0002DF18  20 79 00 FF 89 98                                movea.l (0x00ff8998).l,A0
0002DF1E  10 28 00 03                                      move.b (0x3,A0),D0b
0002DF22  0C 00 00 01                                      cmpi.b #0x1,D0b
; XREF OUT: CONDITIONAL_JUMP to 0002df42
0002DF26  66 1A                                            bne.b 0x0002df42
; XREF OUT: READ to 00ff899c
0002DF28  20 52                                            movea.l (A2),A0
; XREF OUT: READ to 00ff8530
0002DF2A  11 79 00 FF 85 30 00 03                          move.b (0x00ff8530).l,(0x3,A0)
; SYMBOL [DEFAULT Label] Global::LAB_0002df32
; XREF IN: UNCONDITIONAL_JUMP from 0002df52
; XREF OUT: READ to 00ff899c
0002DF32  20 52                                            movea.l (A2),A0
0002DF34  11 7C 00 A0 00 02                                move.b #-0x60,(0x2,A0)
; XREF OUT: WRITE to 00ff89a0
0002DF3A  12 BC 00 01                                      move.b #0x1,(A1)
0002DF3E  24 5F                                            movea.l (SP)+,A2
0002DF40  4E 75                                            rts
; SYMBOL [DEFAULT Label] Global::LAB_0002df42
; XREF IN: CONDITIONAL_JUMP from 0002df26
0002DF42  0C 00 00 02                                      cmpi.b #0x2,D0b
; XREF OUT: READ to 00ff899c
0002DF46  20 52                                            movea.l (A2),A0
; XREF OUT: CONDITIONAL_JUMP to 0002df54
0002DF48  66 0A                                            bne.b 0x0002df54
; XREF OUT: READ to 00ff843b
0002DF4A  11 79 00 FF 84 3B 00 03                          move.b (0x00ff843b).l,(0x3,A0)
; XREF OUT: UNCONDITIONAL_JUMP to 0002df32
0002DF52  60 DE                                            bra.b 0x0002df32
; SYMBOL [DEFAULT Label] Global::LAB_0002df54
; XREF IN: CONDITIONAL_JUMP from 0002df48
0002DF54  11 7C 00 B0 00 02                                move.b #-0x50,(0x2,A0)
; XREF OUT: WRITE to 00ff89a0
0002DF5A  42 11                                            clr.b (A1)
0002DF5C  24 5F                                            movea.l (SP)+,A2
0002DF5E  4E 75                                            rts
; END FUNCTION BODY RANGE 0002df0a read_Lambda_adjustment

; FUNCTION 0002df60 write_Lambda_adjustment BODY [[0002df60, 0002dff9]]
; SYMBOL [USER_DEFINED Function] Global::write_Lambda_adjustment
; PLATE: BMS46 catalog label; kind=function; confidence=HIGH_CONFIDENCE; source=BMS46_Q28G_functions_catalog
0002DF60  48 E7 00 38                                      movem.l {  A4 A3 A2},-(SP)
0002DF64  24 7C 00 FF 89 A0                                movea.l #0xff89a0,A2
0002DF6A  26 7C 00 FF 89 9C                                movea.l #0xff899c,A3
0002DF70  28 7C 00 FF 89 98                                movea.l #0xff8998,A4
0002DF76  22 7C 00 FF 84 98                                movea.l #0xff8498,A1
; XREF OUT: READ to 00ff8998
0002DF7C  20 54                                            movea.l (A4),A0
0002DF7E  12 28 00 03                                      move.b (0x3,A0),D1b
0002DF82  0C 01 00 01                                      cmpi.b #0x1,D1b
; XREF OUT: CONDITIONAL_JUMP to 0002dfb6
0002DF86  66 2E                                            bne.b 0x0002dfb6
; XREF OUT: READ to 00ff8498
0002DF88  08 11 00 00                                      btst.b 0x0,(A1)
; XREF OUT: CONDITIONAL_JUMP to 0002df98
0002DF8C  67 0A                                            beq.b 0x0002df98
; XREF OUT: READ to 000085d4
0002DF8E  08 39 00 02 00 00 85 D4                          btst.b 0x2,(0x000085d4).l
; XREF OUT: CONDITIONAL_JUMP to 0002dfa2
0002DF96  67 0A                                            beq.b 0x0002dfa2
; SYMBOL [DEFAULT Label] Global::LAB_0002df98
; XREF IN: CONDITIONAL_JUMP from 0002df8c | CONDITIONAL_JUMP from 0002dfc0
; XREF OUT: READ to 00ff899c
0002DF98  20 53                                            movea.l (A3),A0
0002DF9A  11 7C 00 A2 00 02                                move.b #-0x5e,(0x2,A0)
; XREF OUT: UNCONDITIONAL_JUMP to 0002dff2
0002DFA0  60 50                                            bra.b 0x0002dff2
; SYMBOL [DEFAULT Label] Global::LAB_0002dfa2
; XREF IN: CONDITIONAL_JUMP from 0002df96
; XREF OUT: READ to 00ff8998
0002DFA2  20 54                                            movea.l (A4),A0
; XREF OUT: WRITE to 00ff8530
0002DFA4  13 E8 00 04 00 FF 85 30                          move.b (0x4,A0),(0x00ff8530).l
; SYMBOL [DEFAULT Label] Global::LAB_0002dfac
; XREF IN: UNCONDITIONAL_JUMP from 0002dfe8
; XREF OUT: READ to 00ff899c
0002DFAC  20 53                                            movea.l (A3),A0
0002DFAE  11 7C 00 A0 00 02                                move.b #-0x60,(0x2,A0)
; XREF OUT: UNCONDITIONAL_JUMP to 0002dff2
0002DFB4  60 3C                                            bra.b 0x0002dff2
; SYMBOL [DEFAULT Label] Global::LAB_0002dfb6
; XREF IN: CONDITIONAL_JUMP from 0002df86
0002DFB6  0C 01 00 02                                      cmpi.b #0x2,D1b
; XREF OUT: CONDITIONAL_JUMP to 0002dfea
0002DFBA  66 2E                                            bne.b 0x0002dfea
; XREF OUT: READ to 00ff8498
0002DFBC  08 11 00 00                                      btst.b 0x0,(A1)
; XREF OUT: CONDITIONAL_JUMP to 0002df98
0002DFC0  67 D6                                            beq.b 0x0002df98
; XREF OUT: READ to 00ff8998
0002DFC2  20 54                                            movea.l (A4),A0
0002DFC4  10 28 00 04                                      move.b (0x4,A0),D0b
; XREF OUT: READ to 00008b46
0002DFC8  B0 39 00 00 8B 46                                cmp.b (0x00008b46).l,D0b
; XREF OUT: CONDITIONAL_JUMP to 0002dfea
0002DFCE  62 1A                                            bhi.b 0x0002dfea
; XREF OUT: READ to 00ff8998
0002DFD0  20 54                                            movea.l (A4),A0
0002DFD2  10 28 00 04                                      move.b (0x4,A0),D0b
; XREF OUT: READ to 00008b47
0002DFD6  B0 39 00 00 8B 47                                cmp.b (0x00008b47).l,D0b
; XREF OUT: CONDITIONAL_JUMP to 0002dfea
0002DFDC  65 0C                                            bcs.b 0x0002dfea
; XREF OUT: READ to 00ff8998
0002DFDE  20 54                                            movea.l (A4),A0
; XREF OUT: WRITE to 00ff843b
0002DFE0  13 E8 00 04 00 FF 84 3B                          move.b (0x4,A0),(0x00ff843b).l
; XREF OUT: UNCONDITIONAL_JUMP to 0002dfac
0002DFE8  60 C2                                            bra.b 0x0002dfac
; SYMBOL [DEFAULT Label] Global::LAB_0002dfea
; XREF IN: CONDITIONAL_JUMP from 0002dfba | CONDITIONAL_JUMP from 0002dfce | CONDITIONAL_JUMP from 0002dfdc
; XREF OUT: READ to 00ff899c
0002DFEA  20 53                                            movea.l (A3),A0
0002DFEC  11 7C 00 B0 00 02                                move.b #-0x50,(0x2,A0)
; SYMBOL [DEFAULT Label] Global::LAB_0002dff2
; XREF IN: UNCONDITIONAL_JUMP from 0002dfa0 | UNCONDITIONAL_JUMP from 0002dfb4
; XREF OUT: WRITE to 00ff89a0
0002DFF2  42 12                                            clr.b (A2)
; XREF OUT: READ to Stack[-0xc]
0002DFF4  4C DF 1C 00                                      movem.l (SP)+,{  A2 A3 A4}
0002DFF8  4E 75                                            rts
; END FUNCTION BODY RANGE 0002df60 write_Lambda_adjustment

; FUNCTION 0002dffa apply_Lambda_adjustment BODY [[0002dffa, 0002e083]]
; SYMBOL [USER_DEFINED Function] Global::apply_Lambda_adjustment
; PLATE: BMS46 catalog label; kind=function; confidence=HIGH_CONFIDENCE; source=BMS46_Q28G_functions_catalog
0002DFFA  48 E7 00 38                                      movem.l {  A4 A3 A2},-(SP)
0002DFFE  24 7C 00 FF 84 3B                                movea.l #0xff843b,A2
0002E004  26 7C 00 FF 89 A0                                movea.l #0xff89a0,A3
0002E00A  28 7C 00 FF 89 9C                                movea.l #0xff899c,A4
0002E010  22 7C 00 00 8B 47                                movea.l #0x8b47,A1
; XREF OUT: READ to 00ff8998
0002E016  20 79 00 FF 89 98                                movea.l (0x00ff8998).l,A0
0002E01C  12 28 00 03                                      move.b (0x3,A0),D1b
0002E020  0C 01 00 01                                      cmpi.b #0x1,D1b
; XREF OUT: CONDITIONAL_JUMP to 0002e04e
0002E024  66 28                                            bne.b 0x0002e04e
; XREF OUT: READ to 000085d4
0002E026  08 39 00 02 00 00 85 D4                          btst.b 0x2,(0x000085d4).l
; XREF OUT: CONDITIONAL_JUMP to 0002e03a
0002E02E  67 0A                                            beq.b 0x0002e03a
; XREF OUT: READ to 00ff899c
0002E030  20 54                                            movea.l (A4),A0
0002E032  11 7C 00 A2 00 02                                move.b #-0x5e,(0x2,A0)
; XREF OUT: UNCONDITIONAL_JUMP to 0002e07c
0002E038  60 42                                            bra.b 0x0002e07c
; SYMBOL [DEFAULT Label] Global::LAB_0002e03a
; XREF IN: CONDITIONAL_JUMP from 0002e02e
; XREF OUT: READ to 00ff8530 | WRITE to 00ff9859
0002E03A  13 F9 00 FF 85 30 00 FF 98 59                    move.b (0x00ff8530).l,(0x00ff9859).l
; SYMBOL [DEFAULT Label] Global::LAB_0002e044
; XREF IN: UNCONDITIONAL_JUMP from 0002e072
; XREF OUT: READ to 00ff899c
0002E044  20 54                                            movea.l (A4),A0
0002E046  11 7C 00 A0 00 02                                move.b #-0x60,(0x2,A0)
; XREF OUT: UNCONDITIONAL_JUMP to 0002e07c
0002E04C  60 2E                                            bra.b 0x0002e07c
; SYMBOL [DEFAULT Label] Global::LAB_0002e04e
; XREF IN: CONDITIONAL_JUMP from 0002e024
0002E04E  0C 01 00 02                                      cmpi.b #0x2,D1b
; XREF OUT: CONDITIONAL_JUMP to 0002e074
0002E052  66 20                                            bne.b 0x0002e074
; XREF OUT: READ to 00ff843b
0002E054  10 12                                            move.b (A2),D0b
; XREF OUT: READ to 00008b46
0002E056  B0 39 00 00 8B 46                                cmp.b (0x00008b46).l,D0b
; XREF OUT: CONDITIONAL_JUMP to 0002e064
0002E05C  63 06                                            bls.b 0x0002e064
; XREF OUT: READ to 00008b46 | WRITE to 00ff843b
0002E05E  14 B9 00 00 8B 46                                move.b (0x00008b46).l,(A2)
; SYMBOL [DEFAULT Label] Global::LAB_0002e064
; XREF IN: CONDITIONAL_JUMP from 0002e05c
; XREF OUT: READ to 00ff843b
0002E064  10 12                                            move.b (A2),D0b
; XREF OUT: READ to 00008b47
0002E066  B0 11                                            cmp.b (A1),D0b
; XREF OUT: CONDITIONAL_JUMP to 0002e06c
0002E068  64 02                                            bcc.b 0x0002e06c
; XREF OUT: READ to 00008b47 | WRITE to 00ff843b
0002E06A  14 91                                            move.b (A1),(A2)
; SYMBOL [DEFAULT Label] Global::LAB_0002e06c
; XREF IN: CONDITIONAL_JUMP from 0002e068
; XREF OUT: WRITE to 00ff985a | READ to 00ff843b
0002E06C  13 D2 00 FF 98 5A                                move.b (A2),(0x00ff985a).l
; XREF OUT: UNCONDITIONAL_JUMP to 0002e044
0002E072  60 D0                                            bra.b 0x0002e044
; SYMBOL [DEFAULT Label] Global::LAB_0002e074
; XREF IN: CONDITIONAL_JUMP from 0002e052
; XREF OUT: READ to 00ff899c
0002E074  20 54                                            movea.l (A4),A0
0002E076  11 7C 00 B0 00 02                                move.b #-0x50,(0x2,A0)
; SYMBOL [DEFAULT Label] Global::LAB_0002e07c
; XREF IN: UNCONDITIONAL_JUMP from 0002e038 | UNCONDITIONAL_JUMP from 0002e04c
; XREF OUT: WRITE to 00ff89a0
0002E07C  42 13                                            clr.b (A3)
; XREF OUT: READ to Stack[-0xc]
0002E07E  4C DF 1C 00                                      movem.l (SP)+,{  A2 A3 A4}
0002E082  4E 75                                            rts
; END FUNCTION BODY RANGE 0002dffa apply_Lambda_adjustment

; FUNCTION 0002e09a UNKNOWN_FUN_02E09A BODY [[0002e09a, 0002e0d5]]
; SYMBOL [USER_DEFINED Function] Global::UNKNOWN_FUN_02E09A
; PLATE: BMS46 catalog label; kind=function; confidence=HIGH_CONFIDENCE; source=BMS46_Q28G_functions_catalog
; XREF OUT: DATA to Stack[-0x4]
0002E09A  2F 0A                                            move.l A2,-(SP)
0002E09C  24 7C 00 FF 89 9C                                movea.l #0xff899c,A2
0002E0A2  22 7C 00 FF 98 56                                movea.l #0xff9856,A1
; XREF OUT: READ to 00ff899c
0002E0A8  20 52                                            movea.l (A2),A0
; XREF OUT: READ to 00ff9856
0002E0AA  11 79 00 FF 98 56 00 03                          move.b (0x00ff9856).l,(0x3,A0)
; XREF OUT: READ to 00ff899c
0002E0B2  20 52                                            movea.l (A2),A0
; XREF OUT: READ to 00ff9857
0002E0B4  11 69 00 01 00 04                                move.b (0x1,A1),(0x4,A0)
; XREF OUT: READ to 00ff899c
0002E0BA  20 52                                            movea.l (A2),A0
; XREF OUT: READ to 00ff9858
0002E0BC  11 69 00 02 00 05                                move.b (0x2,A1),(0x5,A0)
; XREF OUT: READ to 00ff899c
0002E0C2  20 52                                            movea.l (A2),A0
0002E0C4  11 7C 00 A0 00 02                                move.b #-0x60,(0x2,A0)
; XREF OUT: WRITE to 00ff89a0
0002E0CA  13 FC 00 03 00 FF 89 A0                          move.b #0x3,(0x00ff89a0).l
0002E0D2  24 5F                                            movea.l (SP)+,A2
0002E0D4  4E 75                                            rts
; END FUNCTION BODY RANGE 0002e09a UNKNOWN_FUN_02E09A