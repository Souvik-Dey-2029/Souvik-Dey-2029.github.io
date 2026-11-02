// SPDX-License-Identifier: MIT
pragma solidity 0.8.20;

/**
 * @title CorrectedVault
 * @notice Corrected vault fixture implementing Checks-Effects-Interactions (CEI).
 * Balance state is decremented before the external call, blocking reentrancy attempts
 * while preserving full legitimate withdrawal capabilities.
 */
contract CorrectedVault {
    mapping(address => uint256) public balances;

    event Deposit(address indexed user, uint256 amount);
    event Withdrawal(address indexed user, uint256 amount);

    function deposit() external payable {
        require(msg.value > 0, "Zero deposit");
        balances[msg.sender] += msg.value;
        emit Deposit(msg.sender, msg.value);
    }

    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "Insufficient balance");

        // Checks-Effects-Interactions: state updated BEFORE external call
        balances[msg.sender] -= amount;

        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Ether transfer failed");

        emit Withdrawal(msg.sender, amount);
    }
}

