# Host unit tests for the RC hovercraft firmware logic. Native g++, no board.
# make -C firmware/host-tests              (build output in ./build unless BUILD=<dir> is given)
# make -C firmware/host-tests rtl          (same tests, right side of every comparison evaluated first)
BUILD ?= build
CXX ?= g++
CXXFLAGS ?= -std=c++11 -Wall -Wextra -Werror -O1 -I../rc_hovercraft
DEPS = test_hover_logic.cpp ../rc_hovercraft/hover_logic.h ../rc_hovercraft/config.h ../rc_hovercraft/pins.h

all: $(BUILD)/test_hover_logic
	$(BUILD)/test_hover_logic

rtl: $(BUILD)/test_hover_logic_rtl
	$(BUILD)/test_hover_logic_rtl

$(BUILD)/test_hover_logic: $(DEPS)
	mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ test_hover_logic.cpp

$(BUILD)/test_hover_logic_rtl: $(DEPS)
	mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -DHOV_FORCE_RTL -o $@ test_hover_logic.cpp

clean:
	rm -f $(BUILD)/test_hover_logic $(BUILD)/test_hover_logic_rtl

.PHONY: all rtl clean
