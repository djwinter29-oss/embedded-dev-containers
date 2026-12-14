#include "control.h"
#include "sensor.h"

bool alarm_active(void)
{
	return sensor_read() >= 100;
}
