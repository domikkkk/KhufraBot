CC = cc

start:
	$(CC) -shared -fPIC \
	$(shell python3-config --includes) \
	Islands.c queue.c ikacalc.c garrison.c \
	$(shell python3-config --ldflags) \
	-o ikacalc.so

test:
	$(CC) -o main Islands.c main.c -lm -O3
