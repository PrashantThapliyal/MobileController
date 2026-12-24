/* 1 MB flash chip. The last two 4 KB sectors hold the settings, so the program can't use them. */
MEMORY
{
  BOOT2 : ORIGIN = 0x10000000, LENGTH = 0x100
  FLASH : ORIGIN = 0x10000100, LENGTH = 1016K - 0x100
  RAM   : ORIGIN = 0x20000000, LENGTH = 256K
}
