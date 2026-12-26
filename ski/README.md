# Snow file of the ski resorts
Makes the one file with the snow forecast of about 3,000 ski resorts that the app Outside: Live Weather reads. `.github/workflows/ski.yml` runs it four times a day. There is no key in here: GitHub signs who is asking and our server checks it.
A change of these files on the main branch starts a trial that makes the file and sends nothing.

Data: ECMWF and NOAA forecasts from Open-Meteo's open data on AWS (CC BY 4.0). Resorts (`list.json`): OpenSkiMap and OpenStreetMap contributors (ODbL).
