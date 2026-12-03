#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <deque>
#include <fstream>
#include <mutex>
#include <string>
#include <vector>
#include <share.h>
#include <atomic>

using FT_STATUS = unsigned long;
using FT_HANDLE = void*;

static constexpr FT_STATUS FT_OK = 0;
static constexpr FT_STATUS FT_INVALID_HANDLE = 1;
static constexpr FT_STATUS FT_DEVICE_NOT_FOUND = 2;
static constexpr DWORD FT_LIST_NUMBER_ONLY = 0x80000000UL;
static constexpr DWORD FT_LIST_BY_INDEX = 0x40000000UL;
static constexpr DWORD FT_OPEN_BY_SERIAL_NUMBER = 1;
static constexpr DWORD FT_OPEN_BY_DESCRIPTION = 2;
static constexpr DWORD FT_OPEN_BY_LOCATION = 4;

struct FakeDevice {
    uint32_t marker = 0x51464654; // "QFFT"
    bool open = false;
    std::deque<unsigned char> rx;
};

struct FtDeviceListInfoNode {
    DWORD Flags;
    DWORD Type;
    DWORD ID;
    DWORD LocId;
    char SerialNumber[16];
    char Description[64];
    FT_HANDLE ftHandle;
};

static FakeDevice g_device;
static HMODULE g_module = nullptr;
static std::mutex g_mutex;
static std::mutex g_log_mutex;
static FILE* g_log_file = nullptr;
static std::atomic<bool> g_log_failed{false};
static unsigned long long g_log_sequence = 0;
static PVOID g_exception_observer = nullptr;

static std::wstring module_directory() {
    wchar_t path[MAX_PATH] = {};
    GetModuleFileNameW(g_module, path, MAX_PATH);
    wchar_t* slash = wcsrchr(path, L'\\');
    if (slash) *(slash + 1) = L'\0';
    return path;
}

static void append_log(const char* format, ...) {
    std::lock_guard<std::mutex> lock(g_log_mutex);
    std::wstring path = module_directory() + L"quickflash_d2xx_capture.log";
    if (!g_log_file) g_log_file = _wfsopen(path.c_str(), L"ab", _SH_DENYNO);
    FILE* file = g_log_file;
    if (!file) { g_log_failed = true; return; }

    SYSTEMTIME st{};
    GetLocalTime(&st);
    std::fprintf(file, "%04u-%02u-%02uT%02u:%02u:%02u.%03u pid=%lu tid=%lu ",
                 st.wYear, st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond,
                 st.wMilliseconds, GetCurrentProcessId(), GetCurrentThreadId());
    std::fprintf(file, "seq=%llu ", ++g_log_sequence);
    va_list args;
    va_start(args, format);
    std::vfprintf(file, format, args);
    va_end(args);
    std::fputc('\n', file);
    if (std::fflush(file) != 0 || std::ferror(file)) g_log_failed = true;
}

static void append_hex(const char* label, const void* data, DWORD length) {
    const auto* bytes = static_cast<const unsigned char*>(data);
    std::string line(label);
    char item[4]{};
    for (DWORD i = 0; i < length; ++i) {
        std::snprintf(item, sizeof(item), "%02X", bytes[i]);
        line.push_back(i == 0 ? ' ' : ' ');
        line.append(item);
    }
    append_log("%s", line.c_str());
}

static bool valid_handle(FT_HANDLE handle) {
    return handle == &g_device && g_device.marker == 0x51464654;
}

static unsigned char xor_bytes(const unsigned char* bytes, size_t length) {
    unsigned char value = 0;
    for (size_t i = 0; i < length; ++i) value ^= bytes[i];
    return value;
}

static void enqueue_bytes(const unsigned char* bytes, size_t length) {
    for (size_t i = 0; i < length; ++i) g_device.rx.push_back(bytes[i]);
}

static void enqueue_packet(unsigned char status, const std::vector<unsigned char>& payload) {
    std::vector<unsigned char> response;
    response.reserve(payload.size() + 4);
    response.push_back(0x12);
    response.push_back(static_cast<unsigned char>(payload.size() + 4));
    response.push_back(status);
    response.insert(response.end(), payload.begin(), payload.end());
    response.push_back(xor_bytes(response.data(), response.size()));
    enqueue_bytes(response.data(), response.size());
    append_hex("EMU_RESPONSE", response.data(), static_cast<DWORD>(response.size()));
}

static std::vector<unsigned char> load_fake_rom() {
    std::wstring path = module_directory() + L"quickflash_fake_rom.bin";
    std::ifstream stream(path, std::ios::binary);
    if (!stream) return {};
    return std::vector<unsigned char>(std::istreambuf_iterator<char>(stream),
                                      std::istreambuf_iterator<char>());
}

static void emulate_read_only_request(const unsigned char* request, DWORD length) {
    // Real K-line/D2XX operation echoes the transmitted telegram first.
    enqueue_bytes(request, length);
    if (length < 4 || request[0] != 0x12 || request[1] != length || xor_bytes(request, length) != 0) {
        append_log("EMU_INVALID_REQUEST");
        return;
    }

    const unsigned char command = request[2];
    if (command == 0x00) {
        static const unsigned char identity[] = {0x31,0x34,0x33,0x30,0x39,0x34,0x30,0x36,0x31,0x30,0x30,0x41,0x37,0x36,0x30,0x30,0x37,0x30,0x30,0x30,0x30,0x31,0x30,0x32,0x31,0x33,0x35,0x31,0x30,0x46,0x30,0x30,0x30,0x30,0x30,0x30,0x34,0x32,0x31,0x37,0x34,0x39};
        enqueue_packet(0xA0, std::vector<unsigned char>(identity, identity + sizeof(identity)));
        return;
    }

    if (command == 0x06 && length == 9) {
        const uint32_t address = (static_cast<uint32_t>(request[3]) << 24) |
                                 (static_cast<uint32_t>(request[4]) << 16) |
                                 (static_cast<uint32_t>(request[5]) << 8) |
                                 static_cast<uint32_t>(request[6]);
        const size_t count = request[7];
        std::vector<unsigned char> rom = load_fake_rom();
        if (count <= 0x60 && address <= rom.size() && count <= rom.size() - address) {
            std::vector<unsigned char> data(rom.begin() + address, rom.begin() + address + count);
            append_log("EMU_MEMORY_READ address=0x%08lX count=%zu", static_cast<unsigned long>(address), count);
            enqueue_packet(0xA0, data);
        } else {
            append_log("EMU_MEMORY_READ_INVALID address=0x%08lX count=%zu rom_size=%zu",
                       static_cast<unsigned long>(address), count, rom.size());
            enqueue_packet(0xB0, {});
        }
        return;
    }

    if (command == 0x0D) {
        std::vector<unsigned char> metadata = {0x01, 0x45, 0x9A};
        metadata.insert(metadata.end(), 42, 0xFF);
        static const unsigned char addresses[] = {
            0x00,0x80,0x10, 0x01,0x44,0xB0, 0x01,0x45,0x9C,
            0x00,0x3F,0xE6, 0x03,0xFC,0xB0, 0x03,0xFD,0x60,
            0x01,0x45,0x9D, 0x03,0xFD,0x20, 0x00,0x3F,0x20
        };
        metadata.insert(metadata.end(), addresses, addresses + sizeof(addresses));
        enqueue_packet(0xA0, metadata);
        return;
    }

    if (command == 0x07 && length == 9 && request[3] == 0x0F) {
        const uint32_t address = (static_cast<uint32_t>(request[4]) << 16) |
                                 (static_cast<uint32_t>(request[5]) << 8) |
                                 static_cast<uint32_t>(request[6]);
        const unsigned char count = request[7];
        if (address == 0 && count == 0) {
            // Firmware case 0x0F, zero-length probe. Q28G's duplicated headers
            // and 0x5AA5 / 0x55FFAA markers evaluate to result code 0x01.
            enqueue_packet(0xA0, {0x0F, 0x00, 0x00, 0x00, 0x00, 0x01});
        } else {
            append_log("EMU_07_0F_READ_PENDING address=0x%06lX count=%u",
                       static_cast<unsigned long>(address), count);
        }
        return;
    }
    if (command == 0x07) {
        append_log("EMU_BLOCKED_07_NON_READ_SUBCOMMAND subcommand=0x%02X", length > 3 ? request[3] : 0xFF);
        return;
    }

    switch (command) {
        case 0x05:
        case 0x43:
        case 0x6C:
        case 0x90:
        case 0x9E:
        case 0x9F:
            append_log("EMU_BLOCKED_STATE_CHANGING_COMMAND command=0x%02X", command);
            return;
        default:
            append_log("EMU_UNSUPPORTED_READ_ONLY_COMMAND command=0x%02X", command);
            return;
    }
}

static LONG CALLBACK observe_exception(EXCEPTION_POINTERS* info) {
    // Observe first-chance CLR exceptions in this isolated process only.
    // Do not handle, suppress or alter the exception or application behavior.
    static thread_local bool inside = false;
    if (inside || info->ExceptionRecord->ExceptionCode != 0xE0434352) return EXCEPTION_CONTINUE_SEARCH;
    inside = true;
    const auto* rec = info->ExceptionRecord;
    append_log("CLR_EXCEPTION code=%08lX hr=%08llX address=%p params=%lu", rec->ExceptionCode,
        (unsigned long long)(rec->NumberParameters ? rec->ExceptionInformation[0] : 0), rec->ExceptionAddress, rec->NumberParameters);
    void* frames[20]{};
    USHORT n = CaptureStackBackTrace(0, 20, frames, nullptr);
    for (USHORT i=0;i<n;++i) append_log("CLR_STACK index=%u pc=%p", i, frames[i]);
    if (rec->NumberParameters && (DWORD)rec->ExceptionInformation[0] == 0x80131502) {
        CONTEXT context = *info->ContextRecord;
        for (int i=0;i<32 && context.Rip;++i) {
            append_log("CLR_UNWIND index=%d rip=%llX rbx=%llX rsi=%llX rdi=%llX rbp=%llX rsp=%llX",
                i, context.Rip,context.Rbx,context.Rsi,context.Rdi,context.Rbp,context.Rsp);
            DWORD64 base=0; auto fn=RtlLookupFunctionEntry(context.Rip,&base,nullptr);
            if (!fn) break;
            PVOID data=nullptr; DWORD64 frame=0;
            RtlVirtualUnwind(UNW_FLAG_NHANDLER,base,context.Rip,fn,&context,&data,&frame,nullptr);
        }
    }
    inside = false;
    return EXCEPTION_CONTINUE_SEARCH;
}

extern "C" BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        g_module = instance;
        DisableThreadLibraryCalls(instance);
        append_log("DLL_PROCESS_ATTACH controlled fake D2XX x64");
        g_exception_observer = AddVectoredExceptionHandler(1, observe_exception);
    } else if (reason == DLL_PROCESS_DETACH) {
        append_log("DLL_PROCESS_DETACH");
        if (g_exception_observer) RemoveVectoredExceptionHandler(g_exception_observer);
        if (g_log_file) { std::fclose(g_log_file); g_log_file = nullptr; }
    }
    return TRUE;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_CreateDeviceInfoList(DWORD* count) {
    if (count) *count = 1;
    append_log("FT_CreateDeviceInfoList -> 1");
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_GetDeviceInfoDetail(
    DWORD index, DWORD* flags, DWORD* type, DWORD* id, DWORD* locId,
    void* serial, void* description, FT_HANDLE* handle) {
    append_log("FT_GetDeviceInfoDetail index=%lu", index);
    if (index != 0) return FT_DEVICE_NOT_FOUND;
    if (flags) *flags = 0;
    if (type) *type = 5; // FT_DEVICE_232R
    if (id) *id = 0x04036001;
    if (locId) *locId = 1;
    if (serial) std::strcpy(static_cast<char*>(serial), "SIMQ28G");
    if (description) std::strcpy(static_cast<char*>(description), "FT232R SIMULATION ONLY");
    if (handle) *handle = g_device.open ? &g_device : nullptr;
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_GetDeviceInfoList(
    FtDeviceListInfoNode* list, DWORD* count) {
    append_log("FT_GetDeviceInfoList");
    if (!count) return FT_OK;
    if (!list) {
        *count = 1;
        return FT_OK;
    }
    if (*count >= 1) {
        std::memset(&list[0], 0, sizeof(list[0]));
        list[0].Type = 5;
        list[0].ID = 0x04036001;
        list[0].LocId = 1;
        std::strcpy(list[0].SerialNumber, "SIMQ28G");
        std::strcpy(list[0].Description, "FT232R SIMULATION ONLY");
        list[0].ftHandle = g_device.open ? &g_device : nullptr;
        *count = 1;
    }
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_ListDevices(void* arg1, void* arg2, DWORD flags) {
    append_log("FT_ListDevices flags=0x%08lX", flags);
    if (flags & FT_LIST_NUMBER_ONLY) {
        if (arg1) *static_cast<DWORD*>(arg1) = 1;
        return FT_OK;
    }
    if (flags & FT_LIST_BY_INDEX) {
        uintptr_t index = reinterpret_cast<uintptr_t>(arg1);
        if (index != 0) return FT_DEVICE_NOT_FOUND;
        if (arg2) {
            const char* value = (flags & FT_OPEN_BY_DESCRIPTION)
                ? "FT232R SIMULATION ONLY" : "SIMQ28G";
            std::strcpy(static_cast<char*>(arg2), value);
        }
        return FT_OK;
    }
    return FT_OK;
}

static FT_STATUS open_fake(FT_HANDLE* handle, const char* source) {
    if (g_log_failed) return 17; // Fail closed if evidence cannot be recorded.
    if (!handle) return FT_INVALID_HANDLE;
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        g_device.open = true;
        g_device.rx.clear();
        *handle = &g_device;
    }
    append_log("%s -> handle=%p", source, *handle);
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_Open(int index, FT_HANDLE* handle) {
    append_log("FT_Open index=%d", index);
    if (index != 0) return FT_DEVICE_NOT_FOUND;
    return open_fake(handle, "FT_Open");
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_OpenEx(void* argument, DWORD flags, FT_HANDLE* handle) {
    if (flags == FT_OPEN_BY_LOCATION) {
        append_log("FT_OpenEx location=%llu", static_cast<unsigned long long>(reinterpret_cast<uintptr_t>(argument)));
    } else {
        append_log("FT_OpenEx flags=0x%08lX argument=%s", flags, argument ? static_cast<const char*>(argument) : "<null>");
    }
    return open_fake(handle, "FT_OpenEx");
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_Close(FT_HANDLE handle) {
    append_log("FT_Close handle=%p", handle);
    if (!valid_handle(handle)) return FT_INVALID_HANDLE;
    std::lock_guard<std::mutex> lock(g_mutex);
    g_device.open = false;
    g_device.rx.clear();
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_Read(
    FT_HANDLE handle, void* buffer, DWORD requested, DWORD* returned) {
    if (returned) *returned = 0;
    if (!valid_handle(handle)) return FT_INVALID_HANDLE;
    DWORD count = 0;
    auto* out = static_cast<unsigned char*>(buffer);
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        while (count < requested && !g_device.rx.empty()) {
            out[count++] = g_device.rx.front();
            g_device.rx.pop_front();
        }
    }
    if (returned) *returned = count;
    if (count) append_hex("RX", out, count);
    else append_log("FT_Read requested=%lu -> 0", requested);
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_Write(
    FT_HANDLE handle, const void* buffer, DWORD requested, DWORD* written) {
    if (written) *written = 0;
    if (!valid_handle(handle)) return FT_INVALID_HANDLE;
    if (buffer && requested) append_hex("TX", buffer, requested);
    else append_log("FT_Write requested=%lu", requested);
    if (g_log_failed) return 17;
    if (buffer && requested) {
        std::lock_guard<std::mutex> lock(g_mutex);
        emulate_read_only_request(static_cast<const unsigned char*>(buffer), requested);
    }
    if (written) *written = requested;
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_GetQueueStatus(FT_HANDLE handle, DWORD* amount) {
    if (!valid_handle(handle)) return FT_INVALID_HANDLE;
    std::lock_guard<std::mutex> lock(g_mutex);
    if (amount) *amount = static_cast<DWORD>(g_device.rx.size());
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_GetQueueStatusEx(FT_HANDLE handle, DWORD* amount) {
    return FT_GetQueueStatus(handle, amount);
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_GetStatus(
    FT_HANDLE handle, DWORD* rx, DWORD* tx, DWORD* events) {
    if (!valid_handle(handle)) return FT_INVALID_HANDLE;
    std::lock_guard<std::mutex> lock(g_mutex);
    if (rx) *rx = static_cast<DWORD>(g_device.rx.size());
    if (tx) *tx = 0;
    if (events) *events = 0;
    return FT_OK;
}

#define SIMPLE_HANDLE_FN(name) \
extern "C" __declspec(dllexport) FT_STATUS WINAPI name(FT_HANDLE handle) { \
    append_log(#name " handle=%p", handle); \
    return valid_handle(handle) ? FT_OK : FT_INVALID_HANDLE; \
}

SIMPLE_HANDLE_FN(FT_ResetDevice)
SIMPLE_HANDLE_FN(FT_ResetPort)
SIMPLE_HANDLE_FN(FT_CyclePort)
SIMPLE_HANDLE_FN(FT_SetDtr)
SIMPLE_HANDLE_FN(FT_ClrDtr)
SIMPLE_HANDLE_FN(FT_SetRts)
SIMPLE_HANDLE_FN(FT_ClrRts)
SIMPLE_HANDLE_FN(FT_SetBreakOn)
SIMPLE_HANDLE_FN(FT_SetBreakOff)

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_Purge(FT_HANDLE handle, DWORD mask) {
    append_log("FT_Purge handle=%p mask=0x%08lX", handle, mask);
    if (!valid_handle(handle)) return FT_INVALID_HANDLE;
    std::lock_guard<std::mutex> lock(g_mutex);
    if (mask & 1) g_device.rx.clear();
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_SetBaudRate(FT_HANDLE handle, DWORD baud) {
    append_log("FT_SetBaudRate handle=%p baud=%lu", handle, baud);
    return valid_handle(handle) ? FT_OK : FT_INVALID_HANDLE;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_SetDivisor(FT_HANDLE handle, unsigned short divisor) {
    append_log("FT_SetDivisor handle=%p divisor=%u", handle, divisor);
    return valid_handle(handle) ? FT_OK : FT_INVALID_HANDLE;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_SetDataCharacteristics(
    FT_HANDLE handle, unsigned char bits, unsigned char stop, unsigned char parity) {
    append_log("FT_SetDataCharacteristics handle=%p bits=%u stop=%u parity=%u", handle, bits, stop, parity);
    return valid_handle(handle) ? FT_OK : FT_INVALID_HANDLE;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_SetFlowControl(
    FT_HANDLE handle, unsigned short flow, unsigned char xon, unsigned char xoff) {
    append_log("FT_SetFlowControl handle=%p flow=0x%04X xon=0x%02X xoff=0x%02X", handle, flow, xon, xoff);
    return valid_handle(handle) ? FT_OK : FT_INVALID_HANDLE;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_SetTimeouts(FT_HANDLE handle, DWORD readMs, DWORD writeMs) {
    append_log("FT_SetTimeouts handle=%p read_ms=%lu write_ms=%lu", handle, readMs, writeMs);
    return valid_handle(handle) ? FT_OK : FT_INVALID_HANDLE;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_SetLatencyTimer(FT_HANDLE handle, unsigned char latency) {
    append_log("FT_SetLatencyTimer handle=%p latency_ms=%u", handle, latency);
    return valid_handle(handle) ? FT_OK : FT_INVALID_HANDLE;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_GetLatencyTimer(FT_HANDLE handle, unsigned char* latency) {
    append_log("FT_GetLatencyTimer handle=%p", handle);
    if (!valid_handle(handle)) return FT_INVALID_HANDLE;
    if (latency) *latency = 1;
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_SetUSBParameters(FT_HANDLE handle, DWORD inSize, DWORD outSize) {
    append_log("FT_SetUSBParameters handle=%p in=%lu out=%lu", handle, inSize, outSize);
    return valid_handle(handle) ? FT_OK : FT_INVALID_HANDLE;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_SetChars(
    FT_HANDLE handle, unsigned char eventChar, unsigned char eventEnable,
    unsigned char errorChar, unsigned char errorEnable) {
    append_log("FT_SetChars handle=%p event=0x%02X/%u error=0x%02X/%u", handle,
               eventChar, eventEnable, errorChar, errorEnable);
    return valid_handle(handle) ? FT_OK : FT_INVALID_HANDLE;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_SetBitMode(
    FT_HANDLE handle, unsigned char mask, unsigned char mode) {
    append_log("FT_SetBitMode handle=%p mask=0x%02X mode=0x%02X", handle, mask, mode);
    return valid_handle(handle) ? FT_OK : FT_INVALID_HANDLE;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_GetBitMode(FT_HANDLE handle, unsigned char* mode) {
    append_log("FT_GetBitMode handle=%p", handle);
    if (!valid_handle(handle)) return FT_INVALID_HANDLE;
    if (mode) *mode = 0;
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_GetDriverVersion(FT_HANDLE handle, DWORD* version) {
    append_log("FT_GetDriverVersion handle=%p", handle);
    if (!valid_handle(handle)) return FT_INVALID_HANDLE;
    if (version) *version = 0x03021501;
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_GetLibraryVersion(DWORD* version) {
    append_log("FT_GetLibraryVersion");
    if (version) *version = 0x03021501;
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_GetComPortNumber(FT_HANDLE handle, long* port) {
    append_log("FT_GetComPortNumber handle=%p", handle);
    if (!valid_handle(handle)) return FT_INVALID_HANDLE;
    if (port) *port = -1;
    return FT_OK;
}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_Stub() {
    append_log("FT_Stub (unimplemented D2XX function called)");
    return FT_OK;
}


extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_ComPortCancelIdle(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_ComPortCancelIdle a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_ComPortIdle(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_ComPortIdle a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_EEPROM_Program(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_EEPROM_Program a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_EEPROM_Read(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_EEPROM_Read a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_EE_Program(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_EE_Program a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_EE_ProgramEx(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_EE_ProgramEx a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_EE_Read(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_EE_Read a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_EE_ReadConfig(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_EE_ReadConfig a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_EE_ReadECC(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_EE_ReadECC a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_EE_ReadEx(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_EE_ReadEx a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_EE_UARead(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_EE_UARead a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_EE_UASize(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_EE_UASize a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_EE_UAWrite(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_EE_UAWrite a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_EE_WriteConfig(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_EE_WriteConfig a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_EraseEE(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_EraseEE a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_Finalise(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_Finalise a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_GetDeviceInfo(FT_HANDLE h,DWORD* type,DWORD* id,void* serial,void* desc,void*) {if(type)*type=5;if(id)*id=0x04036001;if(serial)strcpy((char*)serial,"SIMQ28G");if(desc)strcpy((char*)desc,"FT232R SIMULATION ONLY");append_log("FT_GetDeviceInfo exact FT232R profile");return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_GetEventStatus(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_GetEventStatus a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_GetModemStatus(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_GetModemStatus a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_Initialise(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_Initialise a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_IoCtl(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_IoCtl a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_ReadEE(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_ReadEE a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_Reload(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_Reload a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_Rescan(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_Rescan a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_RestartInTask(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_RestartInTask a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_SetDeadmanTimeout(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_SetDeadmanTimeout a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_SetEventNotification(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_SetEventNotification a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_SetResetPipeRetryCount(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_SetResetPipeRetryCount a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_SetWaitMask(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_SetWaitMask a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_StopInTask(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_StopInTask a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_VendorCmdGet(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_VendorCmdGet a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_VendorCmdGetEx(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_VendorCmdGetEx a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_VendorCmdSet(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_VendorCmdSet a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_VendorCmdSetEx(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_VendorCmdSetEx a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_CancelIo(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_CancelIo a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_ClearCommBreak(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_ClearCommBreak a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_ClearCommError(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_ClearCommError a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_CloseHandle(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_CloseHandle a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_CreateFile(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_CreateFile a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_EscapeCommFunction(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_EscapeCommFunction a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_GetCommMask(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_GetCommMask a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_GetCommModemStatus(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_GetCommModemStatus a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_GetCommState(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_GetCommState a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_GetCommTimeouts(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_GetCommTimeouts a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_GetLastError(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_GetLastError a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_GetOverlappedResult(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_GetOverlappedResult a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_PurgeComm(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_PurgeComm a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_ReadFile(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_ReadFile a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_SetCommBreak(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_SetCommBreak a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_SetCommMask(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_SetCommMask a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_SetCommState(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_SetCommState a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_SetCommTimeouts(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_SetCommTimeouts a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_SetupComm(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_SetupComm a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_WaitCommEvent(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_WaitCommEvent a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_W32_WriteFile(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_W32_WriteFile a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_WaitOnMask(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_WaitOnMask a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}

extern "C" __declspec(dllexport) FT_STATUS WINAPI FT_WriteEE(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d) {append_log("FT_WriteEE a=%llx b=%llx c=%llx d=%llx",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d); return FT_OK;}
