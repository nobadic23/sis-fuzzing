/*
 * parser_buggy.c - parser zapisa s DVIJE NAMJERNE greske 
 *
 * Format : cetiri retka NAZIV:vrijednost, bilo kojim redom,
 * bez dodatnih polja i praznih redaka.
 *   NAME  1-32 znaka, samo slova i razmak
 *   ID    cijeli broj 1-9999
 *   EMAIL 5-64 znaka, tocno jedan '@'
 *   ROLE  admin, user ili guest
 *
 * GRESKA 1: NAME se kopira u char[32] sa strcpy, a duljina se provjerava
 *           tek NAKON kopiranja -> buffer overflow (vidi ga ASan).
 * GRESKA 2: kad ROLE nedostaje, kod svejedno cita njegov pokazivac
 *           (NULL) -> rusenje.
 */
#include <ctype.h>
#include <string.h>
#include "parser.h"

static int name_ok(const char *s)
{
    size_t n = strlen(s);
    size_t i;

    if (n < 1 || n > NAME_MAX_LEN) {
        return 0;
    }
    for (i = 0; i < n; i++) {
        if (!isalpha((unsigned char)s[i]) && s[i] != ' ') {
            return 0;
        }
    }
    return 1;
}

static int parse_id(const char *s)
{
    size_t n = strlen(s);
    size_t i;
    int v = 0;

    if (n < 1 || n > 4) {
        return -1;
    }
    for (i = 0; i < n; i++) {
        if (!isdigit((unsigned char)s[i])) {
            return -1;
        }
        v = v * 10 + (s[i] - '0');
    }
    if (v < ID_MIN || v > ID_MAX) {
        return -1;
    }
    return v;
}

static int email_ok(const char *s)
{
    size_t n = strlen(s);
    size_t i;
    int at = 0;

    if (n < EMAIL_MIN_LEN || n > EMAIL_MAX_LEN) {
        return 0;
    }
    for (i = 0; i < n; i++) {
        if (s[i] == '@') {
            at++;
        }
    }
    return at == 1;
}

int parse_record(const char *buf, size_t len, struct record *out)
{
    char copy[MAX_INPUT + 1];
    const char *name_val = NULL;
    const char *id_val = NULL;
    const char *email_val = NULL;
    const char *role_val = NULL;
    char *line;
    char name[32];          /* GRESKA 1: premalo mjesta za 32 znaka + '\0' */
    enum role role;
    int id;

    if (buf == NULL || len == 0) {
        return PARSE_MISSING_FIELD;
    }
    if (len > MAX_INPUT) {
        return PARSE_BAD_FORMAT;
    }
    if (memchr(buf, '\0', len) != NULL) {
        return PARSE_BAD_FORMAT;       
    }
    memcpy(copy, buf, len);
    copy[len] = '\0';
    if (copy[len - 1] == '\n') {
        copy[len - 1] = '\0';          
    }

    line = copy;
    while (line != NULL) {
        char *next = strchr(line, '\n');
        char *colon;
        const char *key;
        const char *val;

        if (next != NULL) {
            *next = '\0';
            next++;
        }
        if (line[0] == '\0') {
            return PARSE_BAD_FORMAT;   
        }
        colon = strchr(line, ':');
        if (colon == NULL) {
            return PARSE_BAD_FORMAT;   
        }
        *colon = '\0';
        key = line;
        val = colon + 1;

        if (strcmp(key, "NAME") == 0) {
            if (name_val != NULL) return PARSE_UNKNOWN_OR_DUPLICATE;
            name_val = val;
        } else if (strcmp(key, "ID") == 0) {
            if (id_val != NULL) return PARSE_UNKNOWN_OR_DUPLICATE;
            id_val = val;
        } else if (strcmp(key, "EMAIL") == 0) {
            if (email_val != NULL) return PARSE_UNKNOWN_OR_DUPLICATE;
            email_val = val;
        } else if (strcmp(key, "ROLE") == 0) {
            if (role_val != NULL) return PARSE_UNKNOWN_OR_DUPLICATE;
            role_val = val;
        } else {
            return PARSE_UNKNOWN_OR_DUPLICATE;   
        }
        line = next;
    }


    /* GRESKA 2: ROLE se ovdje ne provjerava */
    if (name_val == NULL || id_val == NULL || email_val == NULL) {
        return PARSE_MISSING_FIELD;
    }


    /* GRESKA 2: ako ROLE nedostaje, role_val je NULL i strcmp se rusi */
    if (strcmp(role_val, "admin") == 0) {
        role = ROLE_ADMIN;
    } else if (strcmp(role_val, "user") == 0) {
        role = ROLE_USER;
    } else if (strcmp(role_val, "guest") == 0) {
        role = ROLE_GUEST;
    } else {
        return PARSE_INVALID_VALUE;
    }

    strcpy(name, name_val);
    if (!name_ok(name)) {
        return PARSE_INVALID_VALUE;
    }

    id = parse_id(id_val);
    if (id < 0) {
        return PARSE_INVALID_VALUE;
    }
    if (!email_ok(email_val)) {
        return PARSE_INVALID_VALUE;
    }

    if (out != NULL) {
        strcpy(out->name, name);
        out->id = id;
        strcpy(out->email, email_val);
        out->role = role;
    }
    return PARSE_OK;
}