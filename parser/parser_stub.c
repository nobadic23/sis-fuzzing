#include <string.h>
#include "parser.h"

/* PRIVREMENO!!! uvijek vraca PARSE_OK, sluzi samo da ostali mogu kompajlirati */
int parse_record(const char *buf, size_t len, struct record *out)
{
    (void)buf;
    (void)len;
    if (out != NULL) {
        memset(out, 0, sizeof(*out));
    }
    return PARSE_OK;
}