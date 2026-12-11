ifndef QCONFIG
QCONFIG=qconfig.mk
endif
include $(QCONFIG)
# QNX SDP 8.0: build with qcc -Vgcc_ntoaarch64le or -Vgcc_ntox86_64
include $(MKFILES_ROOT)/qtargets.mk
