// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface IAggregatorV3 {
    function latestRoundData() external view returns (uint80, int256, uint256, uint256, uint80);
}

interface IUniswapV2Pair {
    function getReserves() external view returns (uint112 reserve0, uint112 reserve1, uint32 blockTimestampLast);
}

contract VulnerableOracle {
    IAggregatorV3 public priceFeed;
    IUniswapV2Pair public pair;

    // POSITIVE: Consumes latestRoundData() without checking freshness or round completeness
    function getAssetPrice() external view returns (int256) {
        (, int256 price, , , ) = priceFeed.latestRoundData();
        return price;
    }

    // POSITIVE: Instant spot reserves used for valuation (flash-loan manipulable)
    function getSpotTokenPrice() external view returns (uint256) {
        (uint112 r0, uint112 r1, ) = pair.getReserves();
        return (uint256(r1) * 1e18) / uint256(r0);
    }
}
