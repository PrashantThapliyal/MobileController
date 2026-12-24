/* The last two 2 KB pages of the 128 KB flash hold the settings, so the program can't use them. */
MEMORY
{
  FLASH : ORIGIN = 0x08000000, LENGTH = 124K
  RAM   : ORIGIN = 0x20000000, LENGTH = 24K
}
