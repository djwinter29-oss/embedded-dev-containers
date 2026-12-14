#include <cstdint>
#include <limits>

constexpr std::uint16_t saturating_add(std::uint16_t left, std::uint16_t right)
{
	const auto sum = static_cast<std::uint32_t>(left) + right;
	const auto maximum = std::numeric_limits<std::uint16_t>::max();
	return sum > maximum ? maximum : static_cast<std::uint16_t>(sum);
}

int main()
{
	return saturating_add(12, 30) == 42 &&
	       saturating_add(65535, 1) == 65535 ? 0 : 1;
}
