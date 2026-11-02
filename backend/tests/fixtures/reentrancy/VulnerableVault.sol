// SPDX-License-Identifier: MIT
pragma solidity 0.8.20;

/**
 * @title VulnerableVault
 * @notice Intentionally vulnerable vault fixture for ExploitReplay reentrancy reproduction.
 * Flaw: External transfer `msg.sender.call{value: amount}("")` occurs BEFORE balance deduction,
 * enabling a malicious receiver fallback hook to re-enter `withdraw()`.
 */
contract VulnerableVault {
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

        // External interaction occurs BEFORE balance is deducted (CEI violation)
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Ether transfer failed");

        // State update happens too late!
        unchecked {
            balances[msg.sender] -= amount;
        }

        emit Withdrawal(msg.sender, amount);
    }
}

