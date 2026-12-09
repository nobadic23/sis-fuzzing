/*
 * tcp_server.c - TCP posluzitelj za parser (osoba D)
 *
 * Protokol (README.md, pravilo 3):
 *   - za svaku poruku nova TCP veza na port 5555
 *   - klijent salje 4 bajta duljine (big-endian) pa sadrzaj od najvise 4096 bajtova
 *   - posluzitelj vraca "OK" ili "ERR <kod>" i zatvara vezu
 *   - cekanje na citanje najvise 2 sekunde
 *
 * Kodovi: 0 ispravno -> OK; 1..4 kodovi parsera -> ERR 1..4
 *         5 = duljina veca od 4096 (ERR 5)
 *         6 = prekinuta poruka ili istek vremena (ERR 6)
 *
 * Svaki zahtjev se upisuje u log (stdout) PRIJE poziva parsera, pa ostaje
 * trag i ako parser sruši proces.
 */
#include <arpa/inet.h>
#include <errno.h>
#include <stdarg.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>

#include "../parser/parser.h"

#define PORT          5555
#define MAX_MSG       4096   /* vlastita konstanta, MAX_INPUT postoji i u limits.h */
#define READ_TIMEOUT  2      /* sekunde */
#define ERR_TOO_LARGE 5
#define ERR_TIMEOUT   6

static void log_line(const char *client, const char *fmt, ...) __attribute__((format(printf, 2, 3)));

static void log_line(const char *client, const char *fmt, ...)
{
    char ts[32];
    time_t now = time(NULL);
    struct tm tmv;
    localtime_r(&now, &tmv);
    strftime(ts, sizeof ts, "%Y-%m-%d %H:%M:%S", &tmv);

    printf("%s [%s] ", ts, client);
    va_list ap;
    va_start(ap, fmt);
    vprintf(fmt, ap);
    va_end(ap);
    printf("\n");
    fflush(stdout);
}

/* cita tocno n bajtova; vraca 0 ako je sve procitano, -1 timeout, -2 veza zatvorena prerano, -3 ostala greska */
static int read_exact(int fd, void *dst, size_t n)
{
    uint8_t *p = dst;
    size_t got = 0;
    while (got < n) {
        ssize_t r = recv(fd, p + got, n - got, 0);
        if (r > 0) {
            got += (size_t)r;
        } else if (r == 0) {
            return -2;
        } else if (errno == EINTR) {
            continue;
        } else if (errno == EAGAIN || errno == EWOULDBLOCK) {
            return -1;
        } else {
            return -3;
        }
    }
    return 0;
}

static void reply(int fd, int code)
{
    char msg[16];
    int n = (code == 0) ? snprintf(msg, sizeof msg, "OK\n")
                        : snprintf(msg, sizeof msg, "ERR %d\n", code);
    (void)send(fd, msg, (size_t)n, MSG_NOSIGNAL);
}

static void handle(int fd, const char *client)
{
    struct timeval tv = { READ_TIMEOUT, 0 };
    setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);

    uint32_t net_len;
    int rc = read_exact(fd, &net_len, sizeof net_len);
    if (rc != 0) {
        log_line(client, "greska pri citanju duljine (%s) -> ERR %d",
                 rc == -1 ? "timeout" : rc == -2 ? "veza zatvorena" : "recv", ERR_TIMEOUT);
        reply(fd, ERR_TIMEOUT);
        return;
    }

    uint32_t len = ntohl(net_len);
    if (len > MAX_MSG) {
        log_line(client, "duljina=%u veca od %d -> ERR %d", len, MAX_MSG, ERR_TOO_LARGE);
        reply(fd, ERR_TOO_LARGE);
        return;
    }

    /* malloc tocne duljine: AddressSanitizer tako vidi svako citanje/pisanje preko kraja */
    char *buf = malloc(len ? len : 1);
    if (!buf) {
        log_line(client, "malloc nije uspio");
        return;
    }

    rc = read_exact(fd, buf, len);
    if (rc != 0) {
        log_line(client, "duljina=%u, poruka prekinuta (%s) -> ERR %d", len,
                 rc == -1 ? "timeout" : rc == -2 ? "veza zatvorena" : "recv", ERR_TIMEOUT);
        reply(fd, ERR_TIMEOUT);
        free(buf);
        return;
    }

    log_line(client, "duljina=%u, pozivam parse_record", len);   /* trag prije moguceg rusenja */

    struct record rec;
    memset(&rec, 0, sizeof rec);
    int result = parse_record(buf, len, &rec);

    log_line(client, "duljina=%u, parser=%d -> %s", len, result, result == 0 ? "OK" : "ERR");
    reply(fd, result);
    free(buf);
}

int main(void)
{
    signal(SIGPIPE, SIG_IGN);

    int srv = socket(AF_INET, SOCK_STREAM, 0);
    if (srv < 0) { perror("socket"); return 1; }

    int one = 1;
    setsockopt(srv, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);

    struct sockaddr_in addr = {0};
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_ANY);
    addr.sin_port = htons(PORT);

    if (bind(srv, (struct sockaddr *)&addr, sizeof addr) < 0) { perror("bind"); return 1; }
    if (listen(srv, 16) < 0) { perror("listen"); return 1; }

    log_line("server", "slusam na portu %d", PORT);

    for (;;) {
        struct sockaddr_in cli;
        socklen_t cl = sizeof cli;
        int fd = accept(srv, (struct sockaddr *)&cli, &cl);
        if (fd < 0) {
            if (errno == EINTR) continue;
            perror("accept");
            continue;
        }
        char client[32];
        snprintf(client, sizeof client, "%s:%u", inet_ntoa(cli.sin_addr), ntohs(cli.sin_port));
        handle(fd, client);
        close(fd);
    }
}
