LibreSpeed speed test engine by Federico Dossena, GNU LGPLv3.
https://github.com/librespeed/speedtest

speedtest.js and speedtest_worker.js are copied here unchanged. SignalTruth
points them at its own Flask endpoints (/speedtest/garbage, /speedtest/empty)
and never calls LibreSpeed's getIP backend, so no IP lookup happens.
