// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SecureNumeric {
    // NEGATIVE: Denominator checked against zero
    function computeShare(uint256 totalAmount, uint256 numParticipants) external pure returns (uint256) {
        require(numParticipants > 0, "Zero participants");
        return totalAmount / numParticipants;
    }

    // NEGATIVE: Multiplies first, then divides
    function calculateReward(uint256 amount, uint256 rate, uint256 total) external pure returns (uint256) {
        require(total > 0, "Zero total");
        return (amount * rate) / total;
    }
}
