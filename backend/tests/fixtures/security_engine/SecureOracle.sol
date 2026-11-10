// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface IAggregatorV3 {
    function latestRoundData() external view returns (uint80, int256, uint256, uint256, uint80);
}

contract SecureOracle {
    IAggregatorV3 public immutable priceFeed;
    uint256 public constant MAX_DELAY = 3600;

    constructor(address _feed) {
        priceFeed = IAggregatorV3(_feed);
    }

    // NEGATIVE: Validates updatedAt, price > 0, and answeredInRound
    function getAssetPrice() external view returns (int256) {
        (uint80 roundId, int256 price, , uint256 updatedAt, uint80 answeredInRound) = priceFeed.latestRoundData();
        require(price > 0, "Invalid price");
        require(updatedAt > 0, "Round not complete");
        require(answeredInRound >= roundId, "Stale round");
        require(block.timestamp - updatedAt <= MAX_DELAY, "Price expired");
        return price;
    }
}
