
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
#include <share.h>
#include <cstdint>
#include <cstdarg>
#include <cstring>
#include <mutex>
#include <string>
using S=unsigned long; using H=void*;
static HMODULE selfModule,backend;
static bool tripped=false;
static unsigned authChallenges=0,authKeys=0;
static std::mutex logMutex;
static FILE* logFile;
static std::wstring dir(){wchar_t p[MAX_PATH];GetModuleFileNameW(selfModule,p,MAX_PATH);std::wstring s=p;return s.substr(0,s.find_last_of(L"\\")+1);}
static void log(const char* fmt,...){std::lock_guard<std::mutex> hold(logMutex);if(!logFile)logFile=_wfsopen((dir()+L"proxy.log").c_str(),L"ab",_SH_DENYNO);if(!logFile)return;SYSTEMTIME t;GetSystemTime(&t);LARGE_INTEGER q;QueryPerformanceCounter(&q);fprintf(logFile,"%04d-%02d-%02dT%02d:%02d:%02d.%03dZ qpc=%lld tid=%lu ",t.wYear,t.wMonth,t.wDay,t.wHour,t.wMinute,t.wSecond,t.wMilliseconds,q.QuadPart,GetCurrentThreadId());va_list a;va_start(a,fmt);vfprintf(logFile,fmt,a);va_end(a);fputc('\n',logFile);fflush(logFile);}
static void hex(const char* name,const void* data,DWORD n){std::string s=name;const auto* p=(const unsigned char*)data;char v[4];for(DWORD i=0;i<n;i++){sprintf_s(v," %02X",p[i]);s+=v;}log("%s",s.c_str());}
static FARPROC resolve(const char* name){static std::mutex m;std::lock_guard<std::mutex> hold(m);if(!backend){
#ifdef OFFLINE_BACKEND
std::wstring path=dir()+L"fake_backend.dll";
#else
wchar_t p[MAX_PATH];GetSystemDirectoryW(p,MAX_PATH);std::wstring path=std::wstring(p)+L"\\ftd2xx.dll";
#endif
backend=LoadLibraryExW(path.c_str(),nullptr,LOAD_WITH_ALTERED_SEARCH_PATH);log("BACKEND %ls handle=%p",path.c_str(),backend);
}return backend?GetProcAddress(backend,name):nullptr;}
static bool allowed(const unsigned char* p,DWORD n){if(n<4||n>100||p[0]!=0x12||p[1]!=n)return false;unsigned char x=0;for(DWORD i=0;i<n;i++)x^=p[i];if(x)return false;
if(n==8 && p[2]==0x90)return true;
if(n==4&&(p[2]==0||p[2]==0x0D||p[2]==0xA2))return true;
// Exact zero-length QuickFlash Read Tune probe; no other command 07 accepted.
const unsigned char probe[]={0x12,9,7,15,0,0,0,0,0x13};if(n==9&&!memcmp(p,probe,9))return true;
if(n==9&&p[2]==6&&p[3]==0){unsigned a=(p[4]<<16)|(p[5]<<8)|p[6];return(a==0x2001&&p[7]==12)||(a==0x3FD60&&p[7]==13)||(a>=0x8000&&a<0x10000&&p[7]>0&&p[7]<=96&&a+p[7]<=0x10000);}return false;}
extern "C" BOOL WINAPI DllMain(HINSTANCE h,DWORD why,LPVOID){if(why==DLL_PROCESS_ATTACH){selfModule=h;DisableThreadLibraryCalls(h);}return TRUE;}
extern "C" __declspec(dllexport) S WINAPI FT_Write(H h,const void* p,DWORD n,DWORD* done){if(done)*done=0;if(tripped)return 17;if(!p||!allowed((const unsigned char*)p,n)){tripped=true;log("BLOCKED FT_Write n=%lu; all further TX latched off",n);if(p && n<=512)hex("BLOCKED_TX",p,n);return 17;}if(n==8 && ((const unsigned char*)p)[2]==0x90){const auto* b=(const unsigned char*)p;bool challenge=b[3]==0x42&&b[4]==0x4D&&b[5]==0x57&&b[6]==0x18;
if((challenge && (authKeys>0 || ++authChallenges>6)) || (!challenge && (authChallenges==0 || ++authKeys>1))){tripped=true;log("BLOCKED repeated diagnostic authentication; no further TX");hex("BLOCKED_TX",p,n);return 17;}}
hex("TX",p,n);using F=S(WINAPI*)(H,const void*,DWORD,DWORD*);auto f=(F)resolve("FT_Write");if(!f)return 17;auto s=f(h,p,n,done);log("FT_Write status=%lu sent=%lu",s,done?*done:0);return s;}
extern "C" __declspec(dllexport) S WINAPI FT_Read(H h,void* p,DWORD n,DWORD* done){using F=S(WINAPI*)(H,void*,DWORD,DWORD*);auto f=(F)resolve("FT_Read");if(!f)return 17;log("FT_Read begin requested=%lu",n);auto s=f(h,p,n,done);log("FT_Read end status=%lu got=%lu",s,done?*done:0);if(done&&p&&*done<=n&&*done)hex("RX",p,*done);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_CreateDeviceInfoList(DWORD* count){using F=S(WINAPI*)(DWORD*);auto f=(F)resolve("FT_CreateDeviceInfoList");if(!f)return 17;auto s=f(count);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_GetDeviceInfoDetail(DWORD index,DWORD* flags,DWORD* type,DWORD* id,DWORD* loc,void* serial,void* description,H* handle){log("FT_GetDeviceInfoDetail index=%llu flags=%llu type=%llu id=%llu loc=%llu serial=%llu description=%llu handle=%llu",(unsigned long long)(uintptr_t)index,(unsigned long long)(uintptr_t)flags,(unsigned long long)(uintptr_t)type,(unsigned long long)(uintptr_t)id,(unsigned long long)(uintptr_t)loc,(unsigned long long)(uintptr_t)serial,(unsigned long long)(uintptr_t)description,(unsigned long long)(uintptr_t)handle);using F=S(WINAPI*)(DWORD,DWORD*,DWORD*,DWORD*,DWORD*,void*,void*,H*);auto f=(F)resolve("FT_GetDeviceInfoDetail");if(!f)return 17;auto s=f(index,flags,type,id,loc,serial,description,handle);log("FT_GetDeviceInfoDetail status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_GetDeviceInfoList(void* list,DWORD* count){log("FT_GetDeviceInfoList list=%llu count=%llu",(unsigned long long)(uintptr_t)list,(unsigned long long)(uintptr_t)count);using F=S(WINAPI*)(void*,DWORD*);auto f=(F)resolve("FT_GetDeviceInfoList");if(!f)return 17;auto s=f(list,count);log("FT_GetDeviceInfoList status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_GetDeviceInfo(H handle,DWORD* type,DWORD* id,void* serial,void* description,void* dummy){log("FT_GetDeviceInfo handle=%llu type=%llu id=%llu serial=%llu description=%llu dummy=%llu",(unsigned long long)(uintptr_t)handle,(unsigned long long)(uintptr_t)type,(unsigned long long)(uintptr_t)id,(unsigned long long)(uintptr_t)serial,(unsigned long long)(uintptr_t)description,(unsigned long long)(uintptr_t)dummy);using F=S(WINAPI*)(H,DWORD*,DWORD*,void*,void*,void*);auto f=(F)resolve("FT_GetDeviceInfo");if(!f)return 17;auto s=f(handle,type,id,serial,description,dummy);log("FT_GetDeviceInfo status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_ListDevices(void* a,void* b,DWORD flags){log("FT_ListDevices a=%llu b=%llu flags=%llu",(unsigned long long)(uintptr_t)a,(unsigned long long)(uintptr_t)b,(unsigned long long)(uintptr_t)flags);using F=S(WINAPI*)(void*,void*,DWORD);auto f=(F)resolve("FT_ListDevices");if(!f)return 17;auto s=f(a,b,flags);log("FT_ListDevices status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_OpenEx(void* arg,DWORD flags,H* handle){
#ifndef OFFLINE_BACKEND
if(flags!=1 || !arg || strcmp((const char*)arg,"DEMO0001")){log("BLOCKED unexpected device");return 2;}
#endif
log("FT_OpenEx arg=%llu flags=%llu handle=%llu",(unsigned long long)(uintptr_t)arg,(unsigned long long)(uintptr_t)flags,(unsigned long long)(uintptr_t)handle);using F=S(WINAPI*)(void*,DWORD,H*);auto f=(F)resolve("FT_OpenEx");if(!f)return 17;auto s=f(arg,flags,handle);log("FT_OpenEx status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_Open(int index,H* handle){log("FT_Open index=%llu handle=%llu",(unsigned long long)(uintptr_t)index,(unsigned long long)(uintptr_t)handle);using F=S(WINAPI*)(int,H*);auto f=(F)resolve("FT_Open");if(!f)return 17;auto s=f(index,handle);log("FT_Open status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_Close(H handle){log("FT_Close handle=%llu",(unsigned long long)(uintptr_t)handle);using F=S(WINAPI*)(H);auto f=(F)resolve("FT_Close");if(!f)return 17;auto s=f(handle);log("FT_Close status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_GetQueueStatus(H handle,DWORD* count){using F=S(WINAPI*)(H,DWORD*);auto f=(F)resolve("FT_GetQueueStatus");if(!f)return 17;auto s=f(handle,count);if(s==0&&count&&*count)log("QUEUE bytes=%lu",*count);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_GetStatus(H handle,DWORD* rx,DWORD* tx,DWORD* events){using F=S(WINAPI*)(H,DWORD*,DWORD*,DWORD*);auto f=(F)resolve("FT_GetStatus");if(!f)return 17;auto s=f(handle,rx,tx,events);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_SetBaudRate(H handle,DWORD baud){log("FT_SetBaudRate handle=%llu baud=%llu",(unsigned long long)(uintptr_t)handle,(unsigned long long)(uintptr_t)baud);using F=S(WINAPI*)(H,DWORD);auto f=(F)resolve("FT_SetBaudRate");if(!f)return 17;auto s=f(handle,baud);log("FT_SetBaudRate status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_SetDataCharacteristics(H handle,unsigned char bits,unsigned char stop,unsigned char parity){log("FT_SetDataCharacteristics handle=%llu bits=%llu stop=%llu parity=%llu",(unsigned long long)(uintptr_t)handle,(unsigned long long)(uintptr_t)bits,(unsigned long long)(uintptr_t)stop,(unsigned long long)(uintptr_t)parity);using F=S(WINAPI*)(H,unsigned char,unsigned char,unsigned char);auto f=(F)resolve("FT_SetDataCharacteristics");if(!f)return 17;auto s=f(handle,bits,stop,parity);log("FT_SetDataCharacteristics status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_SetFlowControl(H handle,unsigned short flow,unsigned char xon,unsigned char xoff){log("FT_SetFlowControl handle=%llu flow=%llu xon=%llu xoff=%llu",(unsigned long long)(uintptr_t)handle,(unsigned long long)(uintptr_t)flow,(unsigned long long)(uintptr_t)xon,(unsigned long long)(uintptr_t)xoff);using F=S(WINAPI*)(H,unsigned short,unsigned char,unsigned char);auto f=(F)resolve("FT_SetFlowControl");if(!f)return 17;auto s=f(handle,flow,xon,xoff);log("FT_SetFlowControl status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_SetTimeouts(H handle,DWORD readMs,DWORD writeMs){log("FT_SetTimeouts handle=%llu readMs=%llu writeMs=%llu",(unsigned long long)(uintptr_t)handle,(unsigned long long)(uintptr_t)readMs,(unsigned long long)(uintptr_t)writeMs);using F=S(WINAPI*)(H,DWORD,DWORD);auto f=(F)resolve("FT_SetTimeouts");if(!f)return 17;auto s=f(handle,readMs,writeMs);log("FT_SetTimeouts status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_SetLatencyTimer(H handle,unsigned char latency){log("FT_SetLatencyTimer handle=%llu latency=%llu",(unsigned long long)(uintptr_t)handle,(unsigned long long)(uintptr_t)latency);using F=S(WINAPI*)(H,unsigned char);auto f=(F)resolve("FT_SetLatencyTimer");if(!f)return 17;auto s=f(handle,latency);log("FT_SetLatencyTimer status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_GetLatencyTimer(H handle,unsigned char* latency){log("FT_GetLatencyTimer handle=%llu latency=%llu",(unsigned long long)(uintptr_t)handle,(unsigned long long)(uintptr_t)latency);using F=S(WINAPI*)(H,unsigned char*);auto f=(F)resolve("FT_GetLatencyTimer");if(!f)return 17;auto s=f(handle,latency);log("FT_GetLatencyTimer status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_SetUSBParameters(H handle,DWORD inSize,DWORD outSize){log("FT_SetUSBParameters handle=%llu inSize=%llu outSize=%llu",(unsigned long long)(uintptr_t)handle,(unsigned long long)(uintptr_t)inSize,(unsigned long long)(uintptr_t)outSize);using F=S(WINAPI*)(H,DWORD,DWORD);auto f=(F)resolve("FT_SetUSBParameters");if(!f)return 17;auto s=f(handle,inSize,outSize);log("FT_SetUSBParameters status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_GetDriverVersion(H handle,DWORD* version){log("FT_GetDriverVersion handle=%llu version=%llu",(unsigned long long)(uintptr_t)handle,(unsigned long long)(uintptr_t)version);using F=S(WINAPI*)(H,DWORD*);auto f=(F)resolve("FT_GetDriverVersion");if(!f)return 17;auto s=f(handle,version);log("FT_GetDriverVersion status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_GetLibraryVersion(DWORD* version){log("FT_GetLibraryVersion version=%llu",(unsigned long long)(uintptr_t)version);using F=S(WINAPI*)(DWORD*);auto f=(F)resolve("FT_GetLibraryVersion");if(!f)return 17;auto s=f(version);log("FT_GetLibraryVersion status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_GetComPortNumber(H handle,long* port){log("FT_GetComPortNumber handle=%llu port=%llu",(unsigned long long)(uintptr_t)handle,(unsigned long long)(uintptr_t)port);using F=S(WINAPI*)(H,long*);auto f=(F)resolve("FT_GetComPortNumber");if(!f)return 17;auto s=f(handle,port);log("FT_GetComPortNumber status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_GetModemStatus(H handle,DWORD* status){log("FT_GetModemStatus handle=%llu status=%llu",(unsigned long long)(uintptr_t)handle,(unsigned long long)(uintptr_t)status);using F=S(WINAPI*)(H,DWORD*);auto f=(F)resolve("FT_GetModemStatus");if(!f)return 17;auto s=f(handle,status);log("FT_GetModemStatus status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_SetChars(H handle,unsigned char eventChar,unsigned char eventEnable,unsigned char errorChar,unsigned char errorEnable){log("FT_SetChars handle=%llu eventChar=%llu eventEnable=%llu errorChar=%llu errorEnable=%llu",(unsigned long long)(uintptr_t)handle,(unsigned long long)(uintptr_t)eventChar,(unsigned long long)(uintptr_t)eventEnable,(unsigned long long)(uintptr_t)errorChar,(unsigned long long)(uintptr_t)errorEnable);using F=S(WINAPI*)(H,unsigned char,unsigned char,unsigned char,unsigned char);auto f=(F)resolve("FT_SetChars");if(!f)return 17;auto s=f(handle,eventChar,eventEnable,errorChar,errorEnable);log("FT_SetChars status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_Purge(H handle,DWORD mask){log("FT_Purge handle=%llu mask=%llu",(unsigned long long)(uintptr_t)handle,(unsigned long long)(uintptr_t)mask);using F=S(WINAPI*)(H,DWORD);auto f=(F)resolve("FT_Purge");if(!f)return 17;auto s=f(handle,mask);log("FT_Purge status=%lu",s);return s;}

extern "C" __declspec(dllexport) S WINAPI FT_ClrDtr(){log("BLOCKED unsupported FT_ClrDtr");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_ClrRts(){log("BLOCKED unsupported FT_ClrRts");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_ComPortCancelIdle(){log("BLOCKED unsupported FT_ComPortCancelIdle");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_ComPortIdle(){log("BLOCKED unsupported FT_ComPortIdle");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_CyclePort(){log("BLOCKED unsupported FT_CyclePort");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_EEPROM_Program(){log("BLOCKED unsupported FT_EEPROM_Program");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_EEPROM_Read(){log("BLOCKED unsupported FT_EEPROM_Read");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_EE_Program(){log("BLOCKED unsupported FT_EE_Program");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_EE_ProgramEx(){log("BLOCKED unsupported FT_EE_ProgramEx");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_EE_Read(){log("BLOCKED unsupported FT_EE_Read");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_EE_ReadConfig(){log("BLOCKED unsupported FT_EE_ReadConfig");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_EE_ReadECC(){log("BLOCKED unsupported FT_EE_ReadECC");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_EE_ReadEx(){log("BLOCKED unsupported FT_EE_ReadEx");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_EE_UARead(){log("BLOCKED unsupported FT_EE_UARead");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_EE_UASize(){log("BLOCKED unsupported FT_EE_UASize");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_EE_UAWrite(){log("BLOCKED unsupported FT_EE_UAWrite");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_EE_WriteConfig(){log("BLOCKED unsupported FT_EE_WriteConfig");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_EraseEE(){log("BLOCKED unsupported FT_EraseEE");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_Finalise(){log("BLOCKED unsupported FT_Finalise");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_GetBitMode(){log("BLOCKED unsupported FT_GetBitMode");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_GetEventStatus(){log("BLOCKED unsupported FT_GetEventStatus");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_GetQueueStatusEx(){log("BLOCKED unsupported FT_GetQueueStatusEx");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_Initialise(){log("BLOCKED unsupported FT_Initialise");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_IoCtl(){log("BLOCKED unsupported FT_IoCtl");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_ReadEE(){log("BLOCKED unsupported FT_ReadEE");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_Reload(){log("BLOCKED unsupported FT_Reload");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_Rescan(){log("BLOCKED unsupported FT_Rescan");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_ResetDevice(){log("BLOCKED unsupported FT_ResetDevice");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_ResetPort(){log("BLOCKED unsupported FT_ResetPort");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_RestartInTask(){log("BLOCKED unsupported FT_RestartInTask");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_SetBitMode(){log("BLOCKED unsupported FT_SetBitMode");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_SetBreakOff(){log("BLOCKED unsupported FT_SetBreakOff");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_SetBreakOn(){log("BLOCKED unsupported FT_SetBreakOn");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_SetDeadmanTimeout(){log("BLOCKED unsupported FT_SetDeadmanTimeout");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_SetDivisor(){log("BLOCKED unsupported FT_SetDivisor");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_SetDtr(){log("BLOCKED unsupported FT_SetDtr");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_SetEventNotification(){log("BLOCKED unsupported FT_SetEventNotification");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_SetResetPipeRetryCount(){log("BLOCKED unsupported FT_SetResetPipeRetryCount");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_SetRts(){log("BLOCKED unsupported FT_SetRts");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_SetWaitMask(){log("BLOCKED unsupported FT_SetWaitMask");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_StopInTask(){log("BLOCKED unsupported FT_StopInTask");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_VendorCmdGet(){log("BLOCKED unsupported FT_VendorCmdGet");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_VendorCmdGetEx(){log("BLOCKED unsupported FT_VendorCmdGetEx");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_VendorCmdSet(){log("BLOCKED unsupported FT_VendorCmdSet");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_VendorCmdSetEx(){log("BLOCKED unsupported FT_VendorCmdSetEx");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_CancelIo(){log("BLOCKED unsupported FT_W32_CancelIo");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_ClearCommBreak(){log("BLOCKED unsupported FT_W32_ClearCommBreak");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_ClearCommError(){log("BLOCKED unsupported FT_W32_ClearCommError");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_CloseHandle(){log("BLOCKED unsupported FT_W32_CloseHandle");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_CreateFile(){log("BLOCKED unsupported FT_W32_CreateFile");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_EscapeCommFunction(){log("BLOCKED unsupported FT_W32_EscapeCommFunction");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_GetCommMask(){log("BLOCKED unsupported FT_W32_GetCommMask");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_GetCommModemStatus(){log("BLOCKED unsupported FT_W32_GetCommModemStatus");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_GetCommState(){log("BLOCKED unsupported FT_W32_GetCommState");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_GetCommTimeouts(){log("BLOCKED unsupported FT_W32_GetCommTimeouts");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_GetLastError(){log("BLOCKED unsupported FT_W32_GetLastError");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_GetOverlappedResult(){log("BLOCKED unsupported FT_W32_GetOverlappedResult");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_PurgeComm(){log("BLOCKED unsupported FT_W32_PurgeComm");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_ReadFile(){log("BLOCKED unsupported FT_W32_ReadFile");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_SetCommBreak(){log("BLOCKED unsupported FT_W32_SetCommBreak");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_SetCommMask(){log("BLOCKED unsupported FT_W32_SetCommMask");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_SetCommState(){log("BLOCKED unsupported FT_W32_SetCommState");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_SetCommTimeouts(){log("BLOCKED unsupported FT_W32_SetCommTimeouts");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_SetupComm(){log("BLOCKED unsupported FT_W32_SetupComm");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_WaitCommEvent(){log("BLOCKED unsupported FT_W32_WaitCommEvent");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_W32_WriteFile(){log("BLOCKED unsupported FT_W32_WriteFile");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_WaitOnMask(){log("BLOCKED unsupported FT_WaitOnMask");return 17;}

extern "C" __declspec(dllexport) S WINAPI FT_WriteEE(){log("BLOCKED unsupported FT_WriteEE");return 17;}
