CC ?= cc
PKG_CONFIG ?= pkg-config
PYTHON ?= python3
CLANG_FORMAT ?= clang-format-18
CPPFLAGS += $(shell $(PKG_CONFIG) --cflags gio-2.0)
CFLAGS ?= -std=c11 -Wall -Wextra -g
LDLIBS += $(shell $(PKG_CONFIG) --libs gio-2.0)
SOURCES := service.c client.c

.PHONY: all clean configure check generate format format-check test
all: service client

service: service.c task-dbus.c task-dbus.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ service.c task-dbus.c $(LDLIBS)

client: client.c task-dbus.c task-dbus.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ client.c task-dbus.c $(LDLIBS)

configure:
	$(PYTHON) configure.py

check:
	$(CC) $(CPPFLAGS) $(CFLAGS) -fsyntax-only service.c
	$(CC) $(CPPFLAGS) $(CFLAGS) -fsyntax-only client.c

generate:
	gdbus-codegen --interface-prefix com.example. --c-namespace Demo --generate-c-code task-dbus task-manager.xml

format:
	$(CLANG_FORMAT) -i $(SOURCES)

format-check:
	$(CLANG_FORMAT) --dry-run --Werror $(SOURCES)

test: all
	dbus-run-session -- $(PYTHON) tests/test_dbus.py

clean:
	$(RM) service client
