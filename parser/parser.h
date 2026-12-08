#ifndef PARSER_H
#define PARSER_H

#include <stddef.h>

#define NAME_MAX_LEN   32
#define EMAIL_MIN_LEN  5
#define EMAIL_MAX_LEN  64
#define ID_MIN         1
#define ID_MAX         9999
#define MAX_INPUT      4096   

enum parse_result {
    PARSE_OK                   = 0,
    PARSE_MISSING_FIELD        = 1,
    PARSE_INVALID_VALUE        = 2,
    PARSE_BAD_FORMAT           = 3,
    PARSE_UNKNOWN_OR_DUPLICATE = 4
};

enum role { ROLE_ADMIN, ROLE_USER, ROLE_GUEST };

struct record {
    char name[NAME_MAX_LEN + 1];
    int  id;
    char email[EMAIL_MAX_LEN + 1];
    enum role role;
};

int parse_record(const char *buf, size_t len, struct record *out);

#endif