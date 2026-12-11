from qnx_rtlint.rules import check
def ids(src): return {f.rule for f in check("x.c", src)}
def test_mutex_no_proto(): assert "QNX001" in ids("void f(){ pthread_mutex_init(&m, NULL); }")
def test_mutex_ok(): assert "QNX001" not in ids("void f(){ pthread_mutexattr_setprotocol(&a, PTHREAD_PRIO_INHERIT); pthread_mutex_init(&m,&a);}")
def test_isr_blocking():
    src="const struct sigevent *isr(void *a, int id)\n{\n printf(\"x\");\n return NULL;\n}\nvoid f(){ InterruptAttach(0, isr, 0, 0, 0); }\n"
    assert "QNX002" in ids(src)
def test_msgsend_timeout():
    assert "QNX004" in ids("void f(){ MsgSend(coid,&a,1,&b,1); }")
    assert "QNX004" not in ids("void f(){ TimerTimeout(CLOCK_MONOTONIC,_NTO_TIMEOUT_REPLY,&e,&t,NULL); MsgSend(coid,&a,1,&b,1); }")
def test_no_reply():
    assert "QNX005" in ids("void server(void)\n{\n while(1){ rcvid = MsgReceive(chid,&m,1,NULL); }\n}\n")
    assert "QNX005" not in ids("void server(void)\n{\n while(1){ rcvid = MsgReceive(chid,&m,1,NULL); MsgReply(rcvid,0,NULL,0); }\n}\n")
def test_channel(): assert "QNX006" in ids("void f(){ ChannelCreate(0); }")
def test_resmgr(): assert "QNX007" in ids("void f(){ resmgr_attach(a,b,c,d,e,f,g); }")
def test_cli(tmp_path):
    from qnx_rtlint.cli import main
    (tmp_path/"a.c").write_text("void f(){ ChannelCreate(0); }")
    assert main(["scan", str(tmp_path), "--format", "json"]) == 0
