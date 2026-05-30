// main.go — точка входа Go-агента.
//
// Запуск:  agent.exe [host] [port]
// По умолчанию: 127.0.0.1 9009
package main

import (
	"fmt"
	"os"
	"strconv"
)

const (
	defaultHost = "192.168.0.53"
	defaultPort = 9009
)

func main() {
	host := defaultHost
	port := defaultPort

	if len(os.Args) > 1 {
		host = os.Args[1]
	}
	if len(os.Args) > 2 {
		p, err := strconv.Atoi(os.Args[2])
		if err != nil {
			fmt.Fprintf(os.Stderr, "[agent] неверный порт: %s\n", os.Args[2])
			os.Exit(1)
		}
		port = p
	}

	newAgent(host, port).run()
}
