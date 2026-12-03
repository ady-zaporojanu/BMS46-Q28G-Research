000126a8 movem.l {  A5 A4 A3 A2 D3 D2},-(SP)
000126ac movea.l #0xff899c,A3
000126b2 movea.l #0x1520e,A4
000126b8 movea.l #0xff8998,A5
000126be clr.b (0x00ff89a0).l
000126c4 tst.b (0x00ff8996).l
000126ca bne.b 0x000126da
000126cc movea.l (A3),A0
000126ce move.b #-0x5e,(0x2,A0)
000126d4 movem.l (SP)+,{  D2 D3 A2 A3 A4 A5}
000126d8 rts
000126da clr.w D2w
000126dc movea.l (A5),A0
000126de move.b (0x2,A0),D3b
000126e2 movea.l A4,A2
000126e4 cmp.b (A2),D3b
000126e6 beq.b 0x000126f2
000126e8 addq.l #0x6,A2
000126ea addq.w #0x1,D2w
000126ec cmpi.w #0x1b,D2w
000126f0 bcs.b 0x000126e4
000126f2 cmpi.w #0x1b,D2w
000126f6 bcs.b 0x00012706
000126f8 movea.l (A3),A0
000126fa move.b #-0x1,(0x2,A0)
00012700 movem.l (SP)+,{  D2 D3 A2 A3 A4 A5}
00012704 rts
00012706 move.w D2w,D0w
00012708 ext.l D0
0001270a move.l D0,D1
0001270c add.l D0,D0
0001270e add.l D1,D0
00012710 tst.b (0x1,A4,D0*0x2)
00012714 bne.b 0x00012720
00012716 cmpi.b #0x1,(0x00ff8997).l
0001271e beq.b 0x000126cc
00012720 move.b #0x1,(0x00ff89a2).l
00012728 btst.b 0x1,(0x00ff8a34).l
00012730 beq.b 0x00012756
00012732 movea.l (A5),A0
00012734 cmpi.b #-0x70,(0x2,A0)
0001273a beq.b 0x00012756
0001273c btst.b 0x5,(0x00ff8a35).l
00012744 beq.b 0x000126cc
00012746 jsr 0x00013022.l
0001274c jsr 0x00012fd4.l
00012752 bra.w 0x000126cc
00012756 move.w D2w,D0w
00012758 ext.l D0
0001275a move.l D0,D1
0001275c add.l D0,D0
0001275e add.l D1,D0
00012760 movea.l (0x2,A4,D0*0x2),A0
00012764 jsr (A0)
00012766 movem.l (SP)+,{  D2 D3 A2 A3 A4 A5}
0001276a rts