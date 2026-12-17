CC ?= cc
CFLAGS ?= -std=c99 -Wall -Wextra -Werror -O2

test: build/test_brake_fault
	./build/test_brake_fault

build/test_brake_fault: src/brake_fault.c src/brake_fault.h test/test_brake_fault.c
	mkdir -p build
	$(CC) $(CFLAGS) -Isrc src/brake_fault.c test/test_brake_fault.c -o $@

clean:
	rm -rf build

.PHONY: test clean
