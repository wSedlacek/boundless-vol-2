#ifndef POKEBW3DS_BUILD_POLICY_H
#define POKEBW3DS_BUILD_POLICY_H

#include <stdlib.h>

/* Diagnostics may read switches only in explicitly compiled debug builds. */
#if defined(PORT_DEBUG) && PORT_DEBUG
#define PORT_DEBUG_ENV(name) getenv(name)
#else
#define PORT_DEBUG_ENV(name) ((char *)0)
#endif

#endif
