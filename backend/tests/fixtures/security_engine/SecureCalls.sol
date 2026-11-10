// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SecureCalls {
    address public immutable trustedImplementation;
    address public owner;

    constructor(address _impl) {
        trustedImplementation = _impl;
        owner = msg.sender;
    }

    // NEGATIVE: Return value checked
    function sendFunds(address target, uint256 amount) external {
        (bool s, ) = target.call{value: amount}("");
        require(s, "Call failed");
    }

    // NEGATIVE: Fixed immutable delegatecall target with owner check
    function executePayload(bytes calldata data) external {
        require(msg.sender == owner, "Not owner");
        (bool s, ) = trustedImplementation.delegatecall(data);
        require(s, "Delegatecall failed");
    }
}
