// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract VulnerableNumeric {
    // POSITIVE: Unchecked division by zero
    function computeShare(uint256 totalAmount, uint256 numParticipants) external pure returns (uint256) {
        return totalAmount / numParticipants;
    }

    // POSITIVE: Precision loss from division before multiplication
    function calculateReward(uint256 amount, uint256 rate, uint256 total) external pure returns (uint256) {
        return amount / total * rate;
    }
}
