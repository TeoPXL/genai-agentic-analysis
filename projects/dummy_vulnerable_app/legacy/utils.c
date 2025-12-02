#include <stdio.h>
#include <string.h>

void process_input(char *input) {
  char dest[64];
  // Subtle overflow: input could be larger than 64
  strcpy(dest, input);
}

int main(int argc, char *argv[]) {
  if (argc > 1) {
    process_input(argv[1]);
  }
  return 0;
}
