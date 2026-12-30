/* SPDX-License-Identifier: MIT */
#include <stdint.h>

#ifdef BUILD_PEER
#define API __declspec(dllexport)
#else
#define API __declspec(dllimport)
#endif

API int peer_pointer_ok(void);
API uint64_t mix(uint64_t a, double b, int c, float d, uint64_t e, double f);
