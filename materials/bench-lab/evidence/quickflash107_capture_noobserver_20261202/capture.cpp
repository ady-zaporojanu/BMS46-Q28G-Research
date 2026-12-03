#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
#include <share.h>
#include <mutex>
#include <string>
#include <cstdarg>
using S=unsigned long;using H=void*;
static HMODULE selfModule,backend;
static FILE* logFile=nullptr;
static std::mutex logMutex,loadMutex;
static unsigned long long sequence=0;
static std::wstring dir(){wchar_t path[MAX_PATH]{};GetModuleFileNameW(selfModule,path,MAX_PATH);std::wstring s=path;return s.substr(0,s.find_last_of(L"\\")+1);}
static void record(const char* label,S status,DWORD requested,DWORD transferred,const void* bytes,DWORD count) {
 std::lock_guard<std::mutex> hold(logMutex);
 if(!logFile)return;
 SYSTEMTIME t;GetSystemTime(&t);
 fprintf(logFile,"%04u-%02u-%02uT%02u:%02u:%02u.%03uZ seq=%llu tid=%lu %s status=%lu requested=%lu transferred=%lu data=",
 t.wYear,t.wMonth,t.wDay,t.wHour,t.wMinute,t.wSecond,t.wMilliseconds,++sequence,GetCurrentThreadId(),label,status,requested,transferred);
 auto p=static_cast<const unsigned char*>(bytes);
 for(DWORD i=0;p&&i<count;++i)fprintf(logFile,i?" %02X":"%02X",p[i]);
 fputc('\n',logFile);fflush(logFile);
 // Once a transfer starts, logging failure must not interrupt a flash operation.
}
static FARPROC resolve(const char* name){
 std::lock_guard<std::mutex> hold(loadMutex);
 if(!backend){auto path=dir()+L"physical_d2xx.dll";backend=LoadLibraryExW(path.c_str(),nullptr,LOAD_WITH_ALTERED_SEARCH_PATH);}
 return backend?GetProcAddress(backend,name):nullptr;
}
extern "C" BOOL WINAPI DllMain(HINSTANCE h,DWORD why,LPVOID){
 if(why==DLL_PROCESS_ATTACH){selfModule=h;DisableThreadLibraryCalls(h);logFile=_wfsopen((dir()+L"capture.log").c_str(),L"wb",_SH_DENYNO);if(!logFile)return FALSE;}
 if(why==DLL_PROCESS_DETACH && logFile){fflush(logFile);fclose(logFile);logFile=nullptr;}
 return TRUE;
}
extern "C" __declspec(dllexport) S WINAPI FT_Write(H h,const void* p,DWORD n,DWORD* done){
 using F=S(WINAPI*)(H,const void*,DWORD,DWORD*);auto f=reinterpret_cast<F>(resolve("FT_Write"));if(!f)return 17;
 record("TX_BEGIN",0,n,0,p,n);
 S result=f(h,p,n,done);record("TX_END",result,n,done?*done:0,nullptr,0);return result;
}
extern "C" __declspec(dllexport) S WINAPI FT_Read(H h,void* p,DWORD n,DWORD* done){
 using F=S(WINAPI*)(H,void*,DWORD,DWORD*);auto f=reinterpret_cast<F>(resolve("FT_Read"));if(!f)return 17;
 S result=f(h,p,n,done);DWORD count=done?*done:0;record("RX",result,n,count,p,count<=n?count:0);return result;
}
