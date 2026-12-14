#include "unity.h"
#include "control.h"
#include "mock_sensor.h"

void setUp(void) {}
void tearDown(void) {}

void test_alarm_activates_at_threshold(void)
{
	sensor_read_ExpectAndReturn(100);
	TEST_ASSERT_TRUE(alarm_active());
}

void test_alarm_stays_off_below_threshold(void)
{
	sensor_read_ExpectAndReturn(99);
	TEST_ASSERT_FALSE(alarm_active());
}
