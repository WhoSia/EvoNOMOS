package main

type parseFail struct{}

func fail() { panic(parseFail{}) }
