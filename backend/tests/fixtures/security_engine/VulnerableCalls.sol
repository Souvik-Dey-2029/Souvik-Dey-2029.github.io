// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract VulnerableCalls {
    // POSITIVE: Unchecked low-level call return value
    function sendFunds(address target, uint256 amount) external {
        target.call{value: amount}("");
    }

    // POSITIVE: Arbitrary delegatecall target
    function executePayload(address implementation, bytes calldata data) external {
        (bool s, ) = implementation.delegatecall(data);
        require(s);
    }
}
