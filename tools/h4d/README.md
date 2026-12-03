# H4D grip diagnostic IDs

If an H4D-31 grip displays `ID 82:10`, enter `82 10` to recover the English message for that pair. Check that the camera reports **body firmware 2.3.3** before using the result in a repair report. The lookup reads a local copy of CB141208 and verifies the file. Its applicability to other body releases and models is unchecked.

## Prepare the component

From the repository root, run this block in Bash. It downloads the stock package and a pinned copy of Aki Korhonen's decoder to a temporary directory and verifies both before running the decoder. The extraction offset applies to its output, which omits the 12-byte HBF prefix. With component 8 extracted, subsequent lookups run offline using only Python 3's standard library. [Hasselblad release notes](https://cdn.hasselblad.com/archive/2014/11/Read_me_-2_3_3.pdf) · [Decoder source](https://github.com/akeeh/hbh-fw-decrypt/blob/01baf9f7df6035b26cd5352e40df1f9bc5cf260e/hbh-fw-decrypt.py)

```bash
work=$(mktemp -d) && (
    set -eu
    cd "$work"
    curl -fsSL -o CB141208.hbf https://cdn.hasselblad.com/archive/2014/11/CB141208.hbf
    curl -fsSL -o decode.py https://raw.githubusercontent.com/akeeh/hbh-fw-decrypt/01baf9f7df6035b26cd5352e40df1f9bc5cf260e/hbh-fw-decrypt.py
    if command -v sha256sum >/dev/null 2>&1; then
        check=(sha256sum -c)
    else
        check=(shasum -a 256 -c)
    fi
    "${check[@]}" <<'SUMS'
3026e2b7e33f8e45381e1cd195d492c420a5527ff144f9e1ab2be588e5c1db82  CB141208.hbf
388fc3c833ef70b4d7ddd7b2c02f25942412c07fe533738974c19b8d9ca1a678  decode.py
SUMS
    python3 -I decode.py CB141208.hbf -o body.dec
    dd if=body.dec of=c8.bin bs=1 skip=$((0x3af0a)) count=$((0x27260))
)
```

## Look up an event

In the same shell, run the following for event 82 and detail 10.

```bash
python3 tools/h4d/diagnostic_id.py "$work/c8.bin" 82 10
```

```text
AF problem

ID 82:10
```

If the detail is unknown, omit it. The tool prints `{detail}` where the resource calls for that number. Some events display plain text. Event 111 displays only its detail number. For a service report, keep the complete original wording, both numbers if present, the lens model and the operation in progress.

After your last lookup, remove the downloaded and extracted files from this shell.

```bash
rm -f "${work:?}"/{CB141208.hbf,decode.py,body.dec,c8.bin}
rmdir "$work"
```

## Firmware evidence

The tool accepts the 160,352-byte raw component with SHA-256 `c312d6aa54c7a89fe405b62816c2276fd64a6d37e32ab834cfe2550e34103bfc`. Addresses below use image base `0x08000800` and Thumb code.

- **Which entry.** At `0x08019e3c` the grip code compares the event with 136. The unsigned branch at `0x08019e3e` reaches the table only for events 0–135. The PC-relative loads at `0x08019e5a` and `0x08019e60` read the table and text-pool pointers from `0x0801a1c8` and `0x0801a1cc`. The tool follows both pointers, reads one little-endian halfword at `0x080214c8 + 2 × event`, and adds it to the pool address `0x080215da`. The intervening halfword at `0x080215d8` falls outside the event table.
- **What is displayed.** The lookup renders the first length-prefixed text after the record's flag byte. The formatter at `0x08019f96` handles `0x01` as decimal detail, `0x02` as decimal event and `0x0a` as a line break. All other bytes in the 136 primary texts are printable ASCII. The tool skips the flag byte, so the output covers the primary wording. On-camera layout, additional messages and other flag-dependent behaviour are outside the lookup.

For `82:10`, the call at `0x08003a04` queues an earlier request through the builder for descriptor `0xb1`. At `0x08003a18` the caller supplies the returned slot, event `0x52` and detail `0x0a` to the completion check. Slot status 2 leads to the display event. This identifies one route to the message. Determining which physical part failed still requires evidence from the camera.
