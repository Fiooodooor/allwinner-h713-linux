# FEL session report

Use one record per boot. Write the physical PCB and flex markings before changing the device state. Keep a ROM FEL observation, a RAM boot and a cold boot from storage as distinct runs. A matching SoC is not evidence that a different PCB uses the same clocks or GPIOs.

## Collect evidence

1. Connect the intended projector only. Record its PCB and panel markings from the hardware. Run `sunxi-fel version` while the device is still in FEL and save the output. The live option in [`fel-report.py`](fel-report.py) can do this while the board is in FEL. It checks for exactly one Allwinner FEL device and runs only the version command.
2. Record the loader and kernel build identifiers and the files actually used. Start serial or USB console capture before loading a RAM image. When the same USB port re-enumerates, verify the next interface against the intended physical connection.
3. Keep the lamp off until the fan behavior is verified. For Linux storage diagnostics, save the full kernel log and the paths under `/sys/class/mmc_host`. In U-Boot, record `version` and `mmc list` before using `mmc info`. Record the controller address because Linux and U-Boot can number the same host differently.
4. Record whether eMMC actually enumerated. Distinguish a confirmed timeout from a test that did not run. If a probe and a later reprobe both occurred, keep their order and timestamps. Record the result of a normal cold boot separately from any FEL run.

## Assemble the manifest

Run Python 3 on the host. This example uses a saved FEL response so the report can be assembled after the board has left FEL. Omit a field you have not measured.

```sh
python3 fel-report.py --session board-a-ram-01 \
  --pcb TA033_V1.7_38F4 --panel FPC-CXHD006-V1 \
  --fel-log fel-version.txt --boot-mode ram --boot-log kernel.txt \
  --image-revision probe-build-01 --image loader.bin --image kernel.fit \
  --emmc-controller 4022000.mmc --emmc-status not-tested \
  --output board-a-ram-01.json
```

The manifest records the supplied observations, the origin of each value, and each evidence file's basename, size and SHA-256. It leaves out raw log lines and absolute paths. For publication, attach separately reviewed log excerpts and check filenames and free-text fields for private data. Keep full storage copies and credentials outside the report.

## Fields to include in a board report

| Field | Source |
|---|---|
| Retail label, PCB and panel markings | Label, silkscreen and flex photographs |
| FEL SoC ID and boot phase | FEL version output, U-Boot banner and Linux root mount |
| Build identity | Exact commit or release, image digests, Device Tree and boot flags |
| eMMC enumeration and controller | U-Boot output, kernel logs and sysfs paths |
| Panel and cooling result | Observed image, lamp and fan sequence, duration |
| Backup or identification result | Acquisition phase, bytes, verified checksum and offline identification row |
| Open points | Missing captured measurements and tests |
