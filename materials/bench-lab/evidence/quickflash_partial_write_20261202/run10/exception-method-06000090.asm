BASE 7FF87B8B3260 CALLER_NATIVE_OFFSET 79
00007FF87B8B3260 +0000 sub rsp, 0x28
00007FF87B8B3264 +0004 test rcx, rcx
00007FF87B8B3267 +0007 je 0x7ff87b8b32b2
00007FF87B8B3269 +0009 mov rax, qword ptr [rcx]
00007FF87B8B326C +000C movabs r10, 0x7ff475890018
00007FF87B8B3276 +0016 cmp rax, r10
00007FF87B8B3279 +0019 jne 0x7ff87b8b32b2
00007FF87B8B327B +001B mov qword ptr [rsp + 0x30], rcx
00007FF87B8B3280 +0020 mov qword ptr [rsp + 0x38], rdx
00007FF87B8B3285 +0025 mov qword ptr [rsp + 0x40], r8
00007FF87B8B328A +002A mov qword ptr [rsp + 0x48], r9
00007FF87B8B328F +002F mov rax, qword ptr [rcx + 0x28]
00007FF87B8B3293 +0033 mov rcx, qword ptr [rcx + 0x10]
00007FF87B8B3297 +0037 call rax
00007FF87B8B3299 +0039 mov rcx, qword ptr [rsp + 0x30]
00007FF87B8B329E +003E mov rdx, qword ptr [rsp + 0x38]
00007FF87B8B32A3 +0043 mov r8, qword ptr [rsp + 0x40]
00007FF87B8B32A8 +0048 mov r9, qword ptr [rsp + 0x48]
00007FF87B8B32AD +004D test rax, rax
00007FF87B8B32B0 +0050 jne 0x7ff87b8b32c3
00007FF87B8B32B2 +0052 movabs rax, 0x7ff87b841830
00007FF87B8B32BC +005C add rsp, 0x28
00007FF87B8B32C0 +0060 jmp rax
00007FF87B8B32C3 +0063 movabs r10, 0x7ff87b6b40a0
00007FF87B8B32CD +006D movabs rax, 0x7ff8dadcf0c0
00007FF87B8B32D7 +0077 add rsp, 0x28
00007FF87B8B32DB +007B jmp rax
00007FF87B8B32DE +007E add byte ptr [rax], al
00007FF87B8B32E0 +0080 add byte ptr [rax], al
00007FF87B8B32E2 +0082 add byte ptr [rax], al
00007FF87B8B32E4 +0084 add byte ptr [rax], al
00007FF87B8B32E6 +0086 add byte ptr [rax], al
00007FF87B8B32E8 +0088 or byte ptr [rdx], dh
00007FF87B8B32EA +008A mov edi, dword ptr [rbx - 8]
00007FF87B8B32ED +008D jg 0x7ff87b8b32ef
00007FF87B8B32EF +008F add byte ptr [rax + 0x33], al
00007FF87B8B32F2 +0092 add byte ptr [rax], al
00007FF87B8B32F4 +0094 sal byte ptr [rbx], 0
00007FF87B8B32F7 +0097 add ah, bh
00007FF87B8B32F9 +0099 xor al, byte ptr [rax]
00007FF87B8B32FB +009B add byte ptr [rcx], al