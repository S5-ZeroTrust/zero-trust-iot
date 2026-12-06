
package main

import (
    "fmt"
    "net/http"

    "zero-trust-iot/internal/gateway"
)

func healthHandler(w http.ResponseWriter, r *http.Request) {
    fmt.Fprintln(w, "Gateway is running")
}

func main() {

    http.HandleFunc("/health", healthHandler)

    http.HandleFunc(
        "/api/v1/telemetry",
        gateway.TelemetryHandler,
    )

    fmt.Println("Gateway started on port 8080")

    err := http.ListenAndServe(":8080", nil)

    if err != nil {
        fmt.Println(err)
    }
}
