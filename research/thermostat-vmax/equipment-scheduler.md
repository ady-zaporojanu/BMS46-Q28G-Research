# Q28G thermostat: equipment selector and scheduler follow-up

Scope: unchanged canonical `01119700F000Q28G`, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Research names describe observed code, not recovered OEM symbols.

## Resolved: the target selector is detected air-conditioning equipment

The evidence chain is:

1. ICL descriptor `0x0615` receive handler: message **byte 0, bit 7** is copied
   into RAM `FF85D1.bit0` at `33DA4..33DBC`. This is not message byte 1.
2. Tail of fan-demand routine, `23ED0..23EEC`: when `FF8A40.bit0` and
   `FF85D1.bit0` are both set, **OR 1 into `FF9805`**. Otherwise retain it.
   It therefore records a detected condition; loss of that incoming bit does not
   immediately clear the learned equipment flag.
3. Digital-status response builder: `24DB0..24DC0` places `FF9805.bit0` into
   **response byte 7, bit 7**.
4. BMS46DS1 `STATUS_DIGITAL` requests `12 05 0B 04`, copies response bytes 3..7
   into its five-byte local status block. Its `BITS` table maps local byte 4,
   mask/value `0x80`, to both `STAT_V_KLIMA` and `STAT_OV_B_KLIMA`.
5. The PRG exposes `STAT_KLIMA_VORHANDEN` and `STAT_OV_B_KLIMA`. The supplied
   diagnostic XML describes these as A/C installed and A/C detected respectively.
   These are separate from compressor-request/on status fields.
6. Target selection at `1EBB8` uses this same learned flag:

| State while a cooling request is active | Calibration | Raw | Normal temperature domain |
| --- | --- | ---: | ---: |
| A/C detected, bit 0 set | `0x8226` | 177 | approximately 84.75 C |
| A/C not detected, bit 0 clear | `0x8227` | 197 | approximately 99.75 C |

The high-coolant override can instead choose `0x8225`. Inactive state can retain
the previous target; this table is not an unconditional engine temperature target.
This resolves the previously unidentified mode bit and reinforces the correction
to the reversed legacy XDF captions. It does not prove physical thermostat opening
temperature, cooling-system performance, or the effect of changing either value.

The adaptations-reset branch at `2DE58..2DE64` clears the **whole equipment byte**
when request bit 0 is set. No reset was sent to an ECU. Other bits represent other
learned equipment and must not be treated as thermostat-only state.

## Resolved: periodic descriptor intervals, not measured wall-clock timing

Boot code sets VBR=`0x10000` at `10400..10406`. PICR is written `0x0340`
at `152F0`, selecting vector `0x40`; ROM `0x10100` points to `0x10D1C`.
That interrupt invokes periodic processing at `0x117CC`.

`schedule_jobs_1160A` registers these descriptors with `0x116C8`:

| Descriptor | Callback | Callback role | Repeat ticks | Initial extra phase |
| --- | --- | --- | ---: | ---: |
| `0x105D8` | `0x107FA` | Calls thermostat output `0x1EAEA` | 10 | 5 |
| `0x10600` | `0x10AEA` | Calls thermostat control `0x1F0FA` | 977 (`0x03D1`) | 8 |

Each 10-byte descriptor holds callback at +0, flags at +4/+5, repeat count at +6,
initial phase at +8. Registration loads repeat+phase; periodic processing decrements
once per invocation, enqueues on zero, then reloads +6 if flag byte +5 bit 1 is set.
The native test verifies output enqueues at ticks 15,25,35,... and control enqueues
at 985,1962,2939. It substitutes the enqueue operation and interrupt-mask helper;
it does **not** model dispatch latency, actual interrupt handling or callback execution.
The control callback still has its own operating-state gates.

Thus 12 qualifying thermostat updates are on a **977-tick schedule**, not the
10-tick output schedule. Three thousand timer-loop iterations and both native
registrations passed with the unchanged ROM. The 100-step software PWM nominally
spans 1000 ticks, assuming every output callback runs once as scheduled.

## Seconds: conditional calculation only

Native `0x154D8` writes PITR=`0x0008`: modulus 8, prescaling bit clear.
The [MC68336/376 family manual, section 5.4.6](https://www.nxp.com/docs/en/user-guide/MC68336376UM.pdf)
gives `T = 128 * modulus * prescaler * 4 / fref` for the PLL-enabled fast-reference
case, and omits the factor 128 for an external clock. This is a family reference;
the custom MCU's exact clock configuration must be independently confirmed.

**If** the board uses a 4 MHz reference with that PLL-enabled timing path, then:

| Quantity | Conditional value |
| --- | ---: |
| PIT tick | 1.024 ms |
| Control schedule, 977 ticks | 1.000448 s |
| Output schedule, 10 ticks | 10.24 ms |
| Full 100-step output cycle | 1.024 s |

Under those assumptions, twelve qualifying samples correspond to about twelve
seconds of counter qualification. Event-to-qualification delay also depends on
sample phase and retained pending/counter state. **These seconds are not measured
or established for the user's hardware.** Reference frequency, MODCLK/reset strap,
interrupt/dispatch latency and output polarity remain unverified.

## Controller arithmetic: additional bounded verification

Unchanged native slices of `0x1E934` establish the following. All signed clamps use
the low signed 16-bit word, through helper `0x1F144`; addition can wrap before clamp.

- With `FF8555.bit4`, update integral `FF8558` by truncation toward zero of
  `10 * (target - current) / 21`, wrap to signed word, then clamp to [-1000,0].
  Without that enable bit, the integral is retained. Offset `FF8576` is also retained
  in the disabled branch; in the enabled branch stock `0x8278=0` makes it zero.
- With `FF8555.bit5`, calculate the term from target minus reference `FF8564` with
  multiplier35 and divisor1. **Both stock clamp endpoints `0x822E` and `0x8230`
  equal -1000**, so the enabled term becomes -1000 for all tested reference states.
  Disabled clears the term. This does not mean the enable bit is normally set.
- The sum of `FF8556 + FF8558 + FF8562 + FF8576` wraps to a signed word, is clamped
  to [-1000,0], then divided by -10 with truncation toward zero to produce `FF855E`
  in 0..100. It is a demand passed to the separately gated output routine.

[3,216 native boundary cases](controller-native-results.json) cover these branches,
retained states, signed wrap, saturation and duty conversion. The proportional
nonlinear lookup, controller-mode transitions and physical thermal response are
outside this additional test. Do not call this complete PID or plant validation.

## Reproduction and evidence

- [Native bytes, vector/descriptors, full STATUS_DIGITAL job and BITS table](equipment-scheduler-evidence.json)
- [6,588 additional offline test cases and enqueue timeline](equipment-native-results.json)
- [Native test](../../tests/native_thermostat_equipment.py)
- [Controller arithmetic test](../../tests/native_thermostat_controller.py)
- [Ghidra annotation script](../../ghidra_scripts/ApplyThermostatEquipmentFindings.java)

```sh
python tests/native_thermostat_equipment.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output local-work/equipment-results.json
python tests/native_thermostat_controller.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output local-work/controller-results.json
python tools/verify_thermostat_evidence.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin
```

No calibration bytes, ECU settings or physical outputs were changed. These additions
are local follow-up research, separate from the already published v0.2.0 materials.

[Packed-project verification](equipment-project-verification.json) records the new
GZF hash, preserved prior analysis and successful import into a fresh project.
Apply `ApplyThermostatEquipmentFindings.java` after the prior thermostat script;
pass `verify` to check the 14 added comments without modifying the program.
