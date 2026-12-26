# Snow file of the ski resorts
Makes the two files with the forecast of about 3,000 ski resorts that the app Outside: Live Weather reads: snow.bin (snow and temperature) and day.bin (the same with wind, gusts, rain and sky). Both come from one run. When the wind or the cloud can not be read, day.bin is made without them; the snow does not depend on them. `.github/workflows/ski.yml` runs it four times a day. There is no key in here: GitHub signs who is asking and our server checks it.
A change of these files on the main branch starts a trial that makes the files and sends nothing.

Data: ECMWF and NOAA forecasts from Open-Meteo's open data on AWS (CC BY 4.0). Resorts (`list.json`): OpenSkiMap and OpenStreetMap contributors (ODbL).
