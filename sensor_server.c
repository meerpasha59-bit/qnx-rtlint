/* Sample QNX 8.0 sensor server with DELIBERATE real-time bugs for qnx-rtlint. */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <pthread.h>
#include <sched.h>
#include <sys/neutrino.h>
#include <sys/iofunc.h>
#include <sys/dispatch.h>

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;   /* BUG QNX001 */

const struct sigevent *isr_handler(void *area, int id)
{
    printf("irq\n");                                        /* BUG QNX002 */
    return NULL;
}

void *server_thread(void *arg)
{
    struct _pulse msg;
    int chid = ChannelCreate(0);                            /* QNX006 */
    for (;;) {
        int rcvid = MsgReceive(chid, &msg, sizeof msg, NULL);
        if (rcvid == 0) continue;                           /* BUG QNX005 */
        MsgReply(rcvid, 0, NULL, 0);
    }
    return NULL;
}

int client(int coid)
{
    char buf[8];
    return MsgSend(coid, "get", 4, buf, sizeof buf);        /* BUG QNX004 */
}

int main(void)
{
    struct sched_param sp; sp.sched_priority = 60;
    pthread_t t;
    pthread_mutex_init(&lock, NULL);                        /* BUG QNX001 */
    InterruptAttachEvent(5, NULL, 0);
    pthread_create(&t, NULL, server_thread, NULL);
    usleep(1000);                                           /* QNX003 */
    return 0;
}
