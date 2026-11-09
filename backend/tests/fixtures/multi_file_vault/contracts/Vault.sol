// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./interfaces/IVault.sol";
import "./AccessManager.sol";

contract Vault is IVault {
    mapping(address => uint256) public balances;
    AccessManager public accessManager;

    constructor(address _accessManager) {
        accessManager = AccessManager(_accessManager);
    }

    function deposit() external payable override {
        require(!accessManager.paused(), "Vault is paused");
        balances[msg.sender] += msg.value;
    }

    // Classic reentrancy vulnerability: raw call occurs before balance deduction
    function withdraw() external override {
        uint256 amount = balances[msg.sender];
        require(amount > 0, "No balance to withdraw");

        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");

        balances[msg.sender] = 0;
    }

    function getBalance(address user) external view override returns (uint256) {
        return balances[user];
    }
}

