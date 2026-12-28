---
license: cc-by-4.0
pretty_name: Frontier nanosheet line
---

# Frontier nanosheet chip, EUV scanner, and quartz-to-die line

Computed design of a 3-sheet nanosheet chip, the NA 0.55 scanner that prints its 11 nm metal, and the 26-machine line from quartz to a probed die. The same cells build a 6 mm compute die with 254 int8 TOPS at 35.9 W, packaged and cooled by five more machines.

- Paper: `paper/frontier_nanosheet_line.pdf`
- Closing report: `output/PROJECT.txt`
- Source: `frontier/`

The 5 percent in-band conversion is an input. The hydrogen attenuation, 0.0078 /m at 5 Pa, is an input. Distillation is 37 stages in an 11100 mm shell, with a 19.2 mm flood diameter. Stack silicon takes 30 min. Source and drain length is 21 nm. The Siemens yield used for the distillation load is 25 percent, the lower end of a published 25 to 30 percent pilot range. The droplet and the drive-laser pulse are outside the optical design.
