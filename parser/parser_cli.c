#include <stdio.h>
#include "parser.h"

#define CLI_OPEN_ERROR 99

int main(int argc, char *argv[])
{
    char buf[MAX_INPUT];
    size_t len;
    struct record rec;
    FILE *f;
    int rez;

    if (argc >= 2) {
        f = fopen(argv[1], "rb");
        if (f == NULL) {
            perror(argv[1]);
            return CLI_OPEN_ERROR;
        }
    } else {
        f = stdin;
    }

    len = fread(buf, 1, sizeof(buf), f);

    if (f != stdin) {
        fclose(f);
    }

    rez = parse_record(buf, len, &rec);

    printf("%d\n", rez);
    return rez;
}