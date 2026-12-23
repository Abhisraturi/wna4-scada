# WNA-4 stack analyser

## Windows deployment

Download the Windows ZIP from [Releases](https://github.com/Abhisraturi/wna4-scada/releases), extract it and run WNA4.exe on the customer PC. See [DEPLOY.txt](DEPLOY.txt). The gateway runs locally and does not require a cloud service. The release contains no site addresses.

## Run from source

Open [Connections](http://127.0.0.1:8765/#connections). If the gateway is stopped, double-click **Start Live.cmd**. Python 3 is required. Opening Analyser.html directly only previews the screens.

This version uses SCADA/analyser_k8_03_02_2. The private Studio project is excluded. The checked-in screens.json, read-tags.json and tag-map.json support a standalone build. The second analyser and OPC UA settings from the older project are no longer used.

| Modbus TCP device | Project IP | Port | Unit ID | Read tags |
| --- | --- | --- | --- | --- |
| Gas analyser | 127.0.0.1 | 502 | 1 | 3 |
| WNA-4 PLC | 127.0.0.1 | 502 | 1 | 11 |
| Flow meter | 127.0.0.1 | 502 | 1 | 9 |
| Modbus server | 127.0.0.1 | 502 | 1 | 15 |

All default IPs are placeholders. Set the actual device addresses at the site before connecting.

The gas analyser supplies N₂O, NO and NO₂ directly via FC04. Base-1 addresses 1, 3 and 5 map to protocol offsets 0, 2 and 4, respectively. Each reading spans two registers. The PLC handles validation commands and feedback. Stack flow comes from the flow meter at holding register 400001. The settings server is a separate service. Change its loopback address if it runs elsewhere.

1. Verify IP addresses, ports and unit IDs in Connections. Select Use for each required device. Choose the float order confirmed for each device. ABCD means the first wire byte is the most significant. The driver treats 300001, 400001, 100001 and coil 1 as offset zero. Verify against the commissioned HMI before relying on readings.
2. Save & connect begins monitoring. Settings are stored in wna4-connections.json. Restarting the gateway leaves polling stopped. Stop polling stops further reads after current requests finish. Closing a browser tab does not stop the gateway.
3. Overview shows the four measurements, device status and outlet maintenance. Values contains the reference settings. Validation controls the analyser and Flow drift contains the meter checks. The interface does not record history.

## Operator writes

The gateway starts locked. Use Connections to verify the endpoints and select Enable writes for this connection before Save & connect. This enables controls across tabs connected to the same gateway. Stop polling or reconnect without the checkbox to lock writes. The app requires fresh readings and a nonzero unit ID. Only use a trusted local workstation. There is no separate operator login.

Select a value or button and review the destination before Confirm write. A stale value, changed configuration or a missing reading blocks the operation. If the result is uncertain, check the field device before any further command.

The settings server handles the 12 numeric fields as pairs of holding registers. Corrections apply to the generated web app and its polling map. The original Studio files are unchanged.

| Field | Correct tag | First register |
| --- | --- | --- |
| NO maximum | NO_MAX_VALUE_A-1 | 400106 |
| N2O span minimum | N2O_MIN_VALUE_A-1 | 400100 |
| N2O span maximum | N20_MAX_VALUE_A-1 | 400102 |

Outlet maintenance uses Maintaince_2 at settings server coil 4. Flow validation and measurement use settings server coils 1 and 2 as mutually exclusive modes. Changes are read back. Automatic calibration remains disabled.

## Flow meter drift cycles

In Connections select the flow meter and the settings Modbus server. Check both addresses, unit IDs and byte orders. Use the meter-approved Flow drift pulse time in milliseconds. A blank duration locks cycle starts. Enable writes, connect, and open VALIDATION FT. Mode selection uses the settings server. Commands and feedback use the separate flow meter endpoint.

| Cycle | Command coil | Discrete feedback |
| --- | --- | --- |
| Zero | 1 | 100001 |
| Mid-span | 2 | 100002 |
| Span | 3 | 100003 |
| Full drift check | 4 | 100004 |

The gateway checks validation on, measurement off and all four command and feedback signals idle. It rechecks before pulsing the selected coil with function 15. Green indicates active feedback. Command release alone does not confirm cycle completion. Verify meter interlocks and timeout behavior before commissioning. Network or process failure may prevent release. These controls were tested against local test devices only. Run python -B test_drift.py to check mapping and lockouts.

## Analyser PLC

Enter the PLC-approved momentary command duration in milliseconds in Connections. Leaving this blank disables the analyser commands. The server issues a single coil command, releases it and checks the command has cleared. Timing is approximate. A network or process failure may prevent release, so verify PLC-side timeout and interlocks before use. The PLC must enforce process limits. A successful command acknowledgement does not confirm physical operation.

| Operation | Command coil (one-based) | Feedback coil |
| --- | --- | --- |
| Validation mode | 43 | No separate feedback provided |
| Zero | 39 | 40 |
| Low | 45 | 46 |
| Mid | 47 | 48 |
| High / N2O span | 49 | 50 |
| Measure | 35 | 36 |

The other five indicators follow the supplied PLC feedback bits. Direct coil addresses are used. No packed words or adjacent bits are overwritten. Calibration mode and span calibration coils 37 and 41 are excluded. The PLC map supplements the JMobile project. See [Modbus protocol specification](https://www.modbus.org/file/secure/modbusprotocolspecification.pdf) for the underlying function codes.

Run python -B build.py to regenerate Analyser.html and tag-map.json. Run python -B test_writes.py for isolated command checks and python -B test_live.py for loopback Modbus and Edge tests with Playwright and Node.js. No live equipment was used during testing.

## Build Windows packages

On Windows x64 use Python 3.13 with PyInstaller 6.17.0. Run `python -B package_windows.py` to create the generic ZIP and SHA-256 file under dist. The script extracts the ZIP in a temporary directory and runs the executable's self-test.

For a separate customer copy, create an untracked site-defaults.json with one key named `analyser_ip` and an IPv4 string value. Run `python -B package_windows.py --site`. Keep this ZIP private to that site. The generic release and the site copy contain the same executable. The optional file is used only when the analyser has no saved settings.
