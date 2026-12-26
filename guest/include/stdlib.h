#pragma once
#include <stddef.h>
void*malloc(size_t);void*calloc(size_t,size_t);void*realloc(void*,size_t);void free(void*);
int abs(int);int atoi(const char*);double atof(const char*);long strtol(const char*,char**,int);
void exit(int) __attribute__((noreturn));void abort(void) __attribute__((noreturn));int atexit(void(*)(void));char*getenv(const char*);int system(const char*);
