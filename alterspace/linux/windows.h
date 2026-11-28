// The Linux build of the CoopAndreas server (build.py server-linux): the server shares headers with the client, and they
// pull plugin-sdk and injector, which expect <windows.h>. The server uses none of it at run time; these declarations only
// let those headers compile. i686: the packets copy structs as bytes, so the layout must match the 32-bit client.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
typedef uint32_t DWORD; typedef uint16_t WORD; typedef uint8_t BYTE; typedef int BOOL; typedef void* LPVOID; typedef void* HANDLE;
typedef void* HMODULE; typedef void* HINSTANCE; typedef void* HWND; typedef long LONG; typedef unsigned int UINT; typedef char CHAR;
typedef DWORD* PDWORD; typedef const char* LPCSTR; typedef char* LPSTR; typedef uintptr_t ULONG_PTR; typedef size_t SIZE_T;
#include <time.h>
static inline DWORD GetTickCount(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (DWORD)(t.tv_sec * 1000u + t.tv_nsec / 1000000u); }
#define TRUE 1
#define FALSE 0
#define WINAPI
#define __stdcall
#define __cdecl
#define __thiscall
#define __fastcall
#define PAGE_EXECUTE_READWRITE 0x40
static inline BOOL VirtualProtect(void*, size_t, DWORD, DWORD* o) { if (o) *o = 0; return 1; }
static inline HMODULE GetModuleHandleA(const char*) { return 0; }
#define MB_ICONERROR 0x10
#define MB_OK 0
#define GetModuleHandle GetModuleHandleA
static inline int MessageBoxA(void*, const char*, const char*, unsigned) { return 0; }
#define MessageBox MessageBoxA
typedef struct { WORD e_magic; BYTE pad[58]; LONG e_lfanew; } IMAGE_DOS_HEADER, *PIMAGE_DOS_HEADER;
typedef struct { DWORD VirtualAddress; DWORD Size; } IMAGE_DATA_DIRECTORY;
typedef struct { WORD Magic; BYTE pad0[14]; DWORD AddressOfEntryPoint; BYTE pad[72]; DWORD NumberOfRvaAndSizes; IMAGE_DATA_DIRECTORY DataDirectory[16]; } IMAGE_OPTIONAL_HEADER;
typedef struct { WORD Machine; WORD NumberOfSections; DWORD a,b,c; WORD SizeOfOptionalHeader; WORD Characteristics; } IMAGE_FILE_HEADER;
typedef struct { DWORD Signature; IMAGE_FILE_HEADER FileHeader; IMAGE_OPTIONAL_HEADER OptionalHeader; } IMAGE_NT_HEADERS, *PIMAGE_NT_HEADERS;
#define IMAGE_DIRECTORY_ENTRY_IMPORT 1
typedef struct { DWORD OriginalFirstThunk, TimeDateStamp, ForwarderChain, Name, FirstThunk; } IMAGE_IMPORT_DESCRIPTOR, *PIMAGE_IMPORT_DESCRIPTOR;
#ifdef __cplusplus
#include <cstdio>
template <size_t N> static inline int strcpy_s(char (&d)[N], const char* s) { snprintf(d, N, "%s", s); return 0; }
static inline int strcpy_s(char* d, size_t n, const char* s) { snprintf(d, n, "%s", s); return 0; }
#endif

#ifdef __cplusplus
#include <string>
#include <cstring>
namespace std {
template <> struct char_traits<unsigned char> {
  using char_type = unsigned char; using int_type = int; using off_type = streamoff; using pos_type = streampos; using state_type = mbstate_t;
  static constexpr void assign(char_type& a, const char_type& b) noexcept { a = b; }
  static constexpr bool eq(char_type a, char_type b) noexcept { return a == b; }
  static constexpr bool lt(char_type a, char_type b) noexcept { return a < b; }
  static constexpr int compare(const char_type* a, const char_type* b, size_t n) { for (size_t i = 0; i < n; ++i) { if (a[i] < b[i]) return -1; if (b[i] < a[i]) return 1; } return 0; }
  static constexpr size_t length(const char_type* s) { size_t n = 0; while (s[n]) ++n; return n; }
  static constexpr const char_type* find(const char_type* s, size_t n, const char_type& c) { for (size_t i = 0; i < n; ++i) if (s[i] == c) return s + i; return nullptr; }
  static char_type* move(char_type* d, const char_type* s, size_t n) { return (char_type*)memmove(d, s, n); }
  static char_type* copy(char_type* d, const char_type* s, size_t n) { return (char_type*)memcpy(d, s, n); }
  static char_type* assign(char_type* d, size_t n, char_type c) { return (char_type*)memset(d, c, n); }
  static constexpr int_type not_eof(int_type c) noexcept { return c == eof() ? 0 : c; }
  static constexpr char_type to_char_type(int_type c) noexcept { return (char_type)c; }
  static constexpr int_type to_int_type(char_type c) noexcept { return c; }
  static constexpr bool eq_int_type(int_type a, int_type b) noexcept { return a == b; }
  static constexpr int_type eof() noexcept { return -1; }
};
}
#endif
