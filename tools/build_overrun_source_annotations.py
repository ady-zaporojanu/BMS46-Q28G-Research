"""Generate Q28G overrun-source notes and cumulative Ghidra preservation verifier."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_OVERRUN_SOURCES_20261119_V1]'
notes={
0x1CD5E:'Complete original seven-curve loader,30instructions; real15A42. All65536 selectedrawinput pairs plus3000randomstates checked. LoadsA40E,A420,A432,A444,A456,A47A,A468; computes84F2=max(0,8422-84E2). No helper substitutes. Inputs/units raw; these are thresholds/delays, not AFRmaps. Calledat10CC8; period not assigned.',
0x1CDCC:'Selective initializer5instructions:84E8=64,84EA=ROMA3AD(157),clear84ED.bit5,84F5=150. Doesnot itself clearwholeblock or84E5.bit7. FivewholeRAMfillpatterns preserveallother nonstackbytes. Callerinit_Vehicle1070E; surroundingstartup effects separate.',
0x1CDF0:'Complete59instruction selector/monitor. Qualifiedraw8334>113,!84E5.bit2,837C>95: speed832D<10 increments84F3 to70 andrequests254CE(1F,8,1); opposite branch increments84F4 andconditionallyrequests(1F,0,1). Final84EA priority:96A8.bit3 AND8276.bit0=>100; else96A4.bit31=>ROMA3B0(140); elseA3AD(157). DTCstorage substituted. Rawthresholds, no newRPMconversion.',
0xA40E:'Nativeverified curve8334->84DE. X25,63,100,125;values11,13,17,18. Overrun loadentrythreshold; releaseuses min(255,value+15). Physicalinputscale not establishedhere. Real15A42 via1CD5E.',
0xA420:'Nativeverified curve8316->84DC. X24,80,104,171;values100,45,40,28. Base loweroverrun threshold; conditional84DD addition and255clamp occur in1C80A. Rawaxis/values only.',
0xA432:'Nativeverified curve8358->84DD. X10,16,32,56;values0,3,7,15. Added to84DC onlywhen8359==FF in1C80A; not unconditional. Physical8358/8359 interpretation remainsfollowup.',
0xA444:'Nativeverified curve8316->84DF. X64,78,98,171;values9,8,6,5. Copiedto84E6 onoverrunentry. Counts updatedconditionally; no direct milliseconds conversion established.',
0xA456:'Nativeverified curve8334->84E2. X30,50,75,125;values9,24,27,16.1CD5E writes84F2=max(0,8422-84E2); subtractionzero-clamped, notwrapped.',
0xA47A:'Nativeverified curve8374->84E4. X26,102;bothvalues98 in canonicalROM.1C80A selects84E4 orzero for84EF in itsVMAXstate logic. Not a fuelquantitymap.',
0xA468:'Nativeverified curve8334->84E3. X25,100,133,156;values176,176,142,125. Rawloadqualification threshold inintermediate VMAXband. Originalcurve lookup verified.',
0x33634:'Full145instruction ASCreceivehandler validated withpacket32ED2 anddiagnostic259EE/254CE boundaries. All262144 mode/byte3/byte4 combinations checked. Convertedvaluesfloor(130*(byte+1)/256). Acceptedmode10 sets8594.bit5; modes00/01 clearit. Invalidmode requests1B,8,1 andretainsprior inhibit/values; some earlierstatewrites alreadyoccur. No CANhardwarevalidation.',
0x20E54:'Full76instruction intervention routine, no helperstubs.96A4.bits26/27 set85C8.bit6; clear8594.bit5 ONLYif85C7==0, otherwise retain. Valuebounds from859B/85C6/88EA, then85C7floor ifbit5active, output8598. Activationtests ROM000085CA(1), NOT RAMFF85CA. Sourceflags mayretainotherbits onearlyreturns.',
0xFF8594:'BIT5 producerchain now nativelychecked: acceptedASCpayloadbyte0.bit1->85C8.bit1->8594.bit5. Receiver rejects mode/valuecombination withoutclearingoldbit;96A4.bit26 canbypassupdates. Missingmessage clearingdepends ondiagnosticreturn;20E54 faultpathclears onlywhen85C7zero.1C80A usesbit5 toblockentry/forceexit. Softwarestate, not tractionhardwaremeasurement.',
0x33760:'RejectedASCpayload sets85C8.bit4,requests254CE(1B,8,1),returnsbefore8594.bit5/859B/85C7updates. Comparisonuses scaledvalues, notrawpayloadbytes. Priorinhibit/valuesretained; packetstatebits0/1 and8734.bit7 mayalreadyhavechanged.',
0x337FC:'Missing-message branch after254CE(1A,4or8,1): zeroD0b returnswithoutclearinginhibit; nonzero fallsinto clear8594.bit5/8734.bit7,set85C8.bit5,clearbit0. Othermissing paths clearwithoutthisquery. Bothstubreturnvalues tested; realpersistence/returnmeaning remainsoutsidefixture.',
0xFF84EA:'Initialization157 fromA3AD; runtime1CDF0 selects100,140,157 with explicitpriority. Consumer1C80A comparesraw8334 anduses2-count releasehysteresis. Rawvalues are not independently proven physicalRPMhere.'}
src=(ROOT/'ghidra_scripts/ApplySecondaryProducerFindings.java').read_text().replace('ApplySecondaryProducerFindings','ApplyOverrunSourceFindings').replace('[BMWLAB_SECONDARY_PRODUCERS_20261119_V1]',MARK)
s=src.index('        long[] entries=');e=src.index('        for(int i=0;i<entries.length',s)
src=src[:s]+'''        long[] entries={0x1cd5e,0x1cdcc,0x1cdf0};
        String[] oldNames={"PROVISIONAL_CAL_CONSUMER_01CD5E","set_RPM_Limiter","set_Engine_Limiter"};
        String[] names={"Fuel_LoadOverrunAndSpeedThresholds","Fuel_InitializeOverrunState","Fuel_SelectRpmLimitAndMonitorVehicleSpeed"};
'''+src[e:]
s=src.index('        long[] addresses=');e=src.index('        for(int i=0;i<addresses.length',s)
src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in notes)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(x) for x in notes.values())+'\n        };\n'+src[e:]
src=src.replace('secondary-lambda-producers.md; native-secondary-lambda-state.json; native-lambda-schedule.json; secondary-lambda-producer-links.json.','overrun-calibration-asc.md; native-overrun-sources.json.').replace('BMS46_SECONDARY_PRODUCERS_','BMS46_OVERRUN_SOURCES_')
(ROOT/'ghidra_scripts/ApplyOverrunSourceFindings.java').write_text(src,encoding='utf-8')
src=(ROOT/'tools/verify_secondary_producers_project.py').read_text().replace('secondary-producer notes','overrun-source notes').replace('[BMWLAB_SECONDARY_PRODUCERS_20261119_V1]',MARK)
s=src.index('    expected={');e=src.index('    assert set(renames)',s)
src=src[:s]+"    expected={'0001cd5e':('PROVISIONAL_CAL_CONSUMER_01CD5E','Fuel_LoadOverrunAndSpeedThresholds'),\n              '0001cdcc':('set_RPM_Limiter','Fuel_InitializeOverrunState'),\n              '0001cdf0':('set_Engine_Limiter','Fuel_SelectRpmLimitAndMonitorVehicleSpeed')}\n"+src[e:]
src=src.replace('len(notes)==14','len(notes)==16').replace('new_notes=14','new_notes=16').replace('==209262','==348421').replace('((0x2AD0A,345),(0x2ACE4,8))','((0x1CD5E,30),(0x1CDCC,5),(0x1CDF0,59),(0x20E54,76),(0x33634,145))').replace('secondary-producers-instruction-coverage.json','overrun-sources-instruction-coverage.json')
(ROOT/'tools/verify_overrun_sources_project.py').write_text(src,encoding='utf-8')
print('Generated16 notes,3 alias-preserving renames,5-function coverage verification.')
