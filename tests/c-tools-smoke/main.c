static int magnitude(int value) {
  if (value < 0) {
    return -value;
  }
  return value;
}

int main(int argc, char **argv) {
  (void)argv;
  return magnitude(argc - 2);
}
