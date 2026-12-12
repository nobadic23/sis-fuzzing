CC      = gcc
CFLAGS  = -Wall -Wextra -g
AFL_CC  = afl-cc

all: parser_cli_buggy parser_cli_fixed parser_cli_asan parser_cli_fixed_asan parser_cli_gcov

parser_cli_buggy: parser_cli.c parser_buggy.c parser.h
	$(CC) $(CFLAGS) parser_cli.c parser_buggy.c -o $@

parser_cli_fixed: parser_cli.c parser_fixed.c parser.h
	$(CC) $(CFLAGS) parser_cli.c parser_fixed.c -o $@

parser_cli_asan: parser_cli.c parser_buggy.c parser.h
	$(CC) $(CFLAGS) -fsanitize=address parser_cli.c parser_buggy.c -o $@

parser_cli_fixed_asan: parser_cli.c parser_fixed.c parser.h
	$(CC) $(CFLAGS) -fsanitize=address parser_cli.c parser_fixed.c -o $@

parser_cli_gcov: parser_cli.c parser_buggy.c parser.h
	$(CC) $(CFLAGS) --coverage -O0 parser_cli.c parser_buggy.c -o $@

afl: parser_cli_afl

afl_fixed: parser_cli_fixed_afl

parser_cli_afl: parser_cli.c parser_buggy.c parser.h
	$(AFL_CC) $(CFLAGS) parser_cli.c parser_buggy.c -o $@

parser_cli_fixed_afl: parser_cli.c parser_fixed.c parser.h
	$(AFL_CC) $(CFLAGS) parser_cli.c parser_fixed.c -o $@

clean:
	rm -f parser_cli parser_cli_* *.o *.gcda *.gcno *.gcov

.PHONY: all afl afl_fixed clean