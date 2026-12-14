#include <zephyr/fff.h>
#include <zephyr/ztest.h>

DEFINE_FFF_GLOBALS;
FAKE_VALUE_FUNC(int, sensor_read);

static int sample_sensor(void)
{
	return sensor_read();
}

static void reset_fakes(void *fixture)
{
	ARG_UNUSED(fixture);
	RESET_FAKE(sensor_read);
	FFF_RESET_HISTORY();
}

ZTEST(container, test_fake_value_and_call_count)
{
	sensor_read_fake.return_val = 42;

	zassert_equal(sample_sensor(), 42, "Fake return value was not propagated");
	zassert_equal(sensor_read_fake.call_count, 1, "Expected exactly one sensor read");
}

ZTEST(container, test_fake_return_sequence)
{
	int readings[] = { -1, 7 };

	SET_RETURN_SEQ(sensor_read, readings, ARRAY_SIZE(readings));

	zassert_equal(sample_sensor(), -1, "Expected initial sensor error");
	zassert_equal(sample_sensor(), 7, "Expected sensor recovery");
	zassert_equal(sensor_read_fake.call_count, 2, "Expected two sensor reads");
}

ZTEST_SUITE(container, NULL, NULL, reset_fakes, NULL, NULL);
