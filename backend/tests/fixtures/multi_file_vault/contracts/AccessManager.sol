// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract AccessManager {
    address public owner;
    bool public paused;

    event OwnershipTransferred(address indexed previousOwner, address indexed newOwner);

    constructor() {
        owner = msg.sender;
    }

    // Access control vulnerability: Anyone can call and claim ownership
    function transferOwnership(address newOwner) external {
        require(newOwner != address(0), "Invalid address");
        emit OwnershipTransferred(owner, newOwner);
        owner = newOwner;
    }

    // Dangerous selfdestruct opcode callable by anyone
    function emergencyKill() external {
        selfdestruct(payable(owner));
    }

    function setPaused(bool _paused) external {
        require(msg.sender == owner, "Not authorized");
        paused = _paused;
    }
}

