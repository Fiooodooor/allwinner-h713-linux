# Recovering a Heelly HY320 Mini with PCB TA033_V1.7_38F4

This is the owner's recovery record for one projector. It documents the RAM tests, the installation that booted from eMMC, and the checks that made a rollback possible. The upstream board entry is profile-only. No upstream installer profile or release image has been verified for this PCB. [Upstream board report](https://github.com/well0nez/allwinner-h713-linux/pull/29)

## Identify the hardware and the backup

| Item | Result on this unit |
|---|---|
| PCB and assembly | `TA033_V1.7_38F4`, `18-00-0016`, 720P 12V |
| SoC and service mode | Allwinner H713, FEL reported `soc=00001860`, USB `1f3a:efe8` |
| LCD | `FPC-CXHD006-V1`, test image visible at 1280 × 720, U-Boot selector `0x34` |
| Memory | 1 GiB DDR3 and an eMMC user area of 7,818,182,656 bytes |
| Radio | SeekWave `EA6521QF` over SDIO, tested with matching radio firmware |
| UART | Boot output captured from `UART0-TX` and `GND` at 115200 baud. Confirm logic voltage before connecting an adapter. |

After an earlier full flash with a different Magcubic image, vendor BOOT0 initialized RAM and eMMC, then BL31 stopped with `hardware error 3`. FEL remained accessible. The log shows where this boot stopped. It does not establish why.

The verified full eMMC user-area copy predates Debian and follows the earlier flash. Its saved SHA-256 verified after decompression. Offline `h713-install identify` v0.2 reported a stock-format layout with 25 partitions, panel `0x34` at 1280 × 720, and no matching profile. The dump's BOOT0 header declares 640 MHz and matches the July 2024 trial image readback. The vendor UART log reported 636 MHz. Neither value establishes the factory DRAM settings. [Identification and provenance in PR #29](https://github.com/well0nez/allwinner-h713-linux/pull/29#issuecomment-8109052021)

## 1. Stage and verify the RAM boot

1. Match the physical PCB and flex markings. Connect one target to the service USB tool. Confirm FEL with `sunxi-fel version`. The FEL SoC ID confirms the chip. The PCB determines the configuration.
2. Verify the input hashes and use an H713-aware FEL tool with an SPL and U-Boot build already tested on this board. The local baseline included `probe-v0.97.1-beta`, U-Boot source `c97e5c6bb78d0747fc02c213375eadda3734380e` and TF-A source `287dca2fe892e9a911dbcdffc071e5995fac1a99`. The boot artifacts were locally adapted and used matching display firmware obtained by the owner.
3. Use a temporary U-Boot build that waits for the kernel FIT and matching Debian initramfs before booting. This is the observed address layout for that build. The filenames represent verified local build outputs. [Allwinner boot and FEL documentation](https://docs.u-boot.org/en/latest/board/allwinner/sunxi.html)

   ```sh
   sunxi-fel -v uboot heelly-ram.bin \
     write 0x52000000 heelly-simplefb.fit \
     write 0x53000000 heelly-console.uimg
   ```

4. Verify the fan while the lamp is off. On this assembly the tested U-Boot path set PH17, waited two seconds, ran `h713_disp init 0x34 logo`, then set PB5 for the lamp only after display initialization succeeded. A failed initialization clears the lamp output. These GPIO assignments describe the tested specimen. Check the physical fan and use the enclosed projector during powered tests.
5. Test the logo and patterns first. Then verify stable Linux console output, Wi-Fi association, and an authenticated SSH login. Early handoffs produced intermittent patterns or a blank illuminated panel. A later simple framebuffer handoff held the console. Subsequent AFBD tests kept the proven cooling sequence.

## 2. Establish the exact write plan and the rollback

1. Record the eMMC capacity, sector size and existing partition map from the RAM session. Save the original user area and boot spans to separate storage and verify their hashes. Retain the source and acquisition time for each copy. Hardware boot areas, where readable, are separate from the user area.
2. Confirm that the RAM rescue and recovery USB path work before changing persistent storage. Verify that every image file has the expected hash and that its intended range lies within the checked layout. If a sector size, partition boundary or baseline image differs, derive a new plan for the actual device.
3. From RAM, apply only the ranges in the validated plan. Flush and read back each range. Verify the SHA-256 of exactly the bytes written. Stop on a short write or a mismatch and restore the saved original span through the working recovery route.
4. Disconnect service USB and cold boot. Check that the normal start uses eMMC, the fan starts before the lamp, the Debian display stays visible, and SSH works. Keep the known working fallback, original bytes and exact image hashes together.

### Observed installation receipt

The table records the initial verified installation on this specimen. LBAs use 512-byte sectors. This is historical evidence for the original partition map, not a write plan for a different HY320 Mini.

| Component | User-area LBA | Bytes verified |
|---|---:|---:|
| SPL/BOOT0 | 16 | 32,768 |
| U-Boot FIT | 2048 | 916,992 |
| Boot ext4 image on the existing `bootloader_b` partition | 139264 | 33,554,432 |
| Debian ext4 image on the existing root partition | 4998144 | 2,147,483,648 |

The later updater checked a 917,504-byte window at byte offset 1,048,576. That window includes alignment past the initial FIT write length. It checked the exact prior image, backed it up, changed only the sectors containing the boot command, flushed the write and verified the full window. The updated command could load `h.scr` from the boot partition and use a known working fallback if needed. The receipt and original boot bytes are kept offline.

## Confirmed outcome

The owner observed a persistent cold boot, a stable Debian console and the projected IP address with the fan operating. Wi-Fi DHCP and SSH were exercised. An earlier hardware-decoding test produced smooth colour output after a display-path adjustment. The LCD electrical timing, full upstream Device Tree integration, and support for other hardware sold under the same name remain unverified.
