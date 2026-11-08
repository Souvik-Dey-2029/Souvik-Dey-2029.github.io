// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SecureProtocol {
    address public treasury;
    address public owner;

    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }

    // NEGATIVE: Validates newTreasury != address(0)
    function setTreasury(address newTreasury) external onlyOwner {
        require(newTreasury != address(0), "Zero address");
        treasury = newTreasury;
    }

    // NEGATIVE: Commit-reveal / VRF pattern placeholder without insecure block variable hashing
    function requestRandomness() external view returns (bytes32) {
        return keccak256(abi.encodePacked("VRF_REQUEST_NONCE"));
    }
}
