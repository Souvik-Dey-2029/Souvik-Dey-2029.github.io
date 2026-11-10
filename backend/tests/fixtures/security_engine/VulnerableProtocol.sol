// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract VulnerableProtocol {
    address public treasury;

    // POSITIVE: Weak randomness via block.timestamp / blockhash
    function lotteryDraw() external view returns (uint256) {
        return uint256(keccak256(abi.encodePacked(block.timestamp, msg.sender)));
    }

    // POSITIVE: Missing zero-address check on critical address setter
    function setTreasury(address newTreasury) external {
        treasury = newTreasury;
    }
}
