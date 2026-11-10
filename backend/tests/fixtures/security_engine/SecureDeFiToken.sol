// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface IERC20 {
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
}

interface IUniswapV2Router {
    function swapExactTokensForTokens(
        uint amountIn,
        uint amountOutMin,
        address[] calldata path,
        address to,
        uint deadline
    ) external returns (uint[] memory amounts);
}

contract SecureDeFiToken {
    mapping(address => uint256) public userBalances;
    IUniswapV2Router public router;

    // NEGATIVE: Requires explicit minAmountOut parameter and deadline
    function executeSwap(address tokenIn, address tokenOut, uint256 amountIn, uint256 amountOutMin, uint256 deadline) external {
        require(amountOutMin > 0, "Zero slippage");
        require(deadline >= block.timestamp, "Expired");
        address[] memory path = new address[](2);
        path[0] = tokenIn;
        path[1] = tokenOut;
        router.swapExactTokensForTokens(amountIn, amountOutMin, path, msg.sender, deadline);
    }

    // NEGATIVE: Measures balanceBefore vs balanceAfter for fee-on-transfer tokens
    function depositTokens(IERC20 token, uint256 amount) external {
        uint256 balanceBefore = token.balanceOf(address(this));
        require(token.transferFrom(msg.sender, address(this), amount), "Transfer failed");
        uint256 received = token.balanceOf(address(this)) - balanceBefore;
        userBalances[msg.sender] += received;
    }

    // NEGATIVE: Checked ERC20 transfer return value
    function withdrawTokens(IERC20 token, uint256 amount) external {
        require(userBalances[msg.sender] >= amount, "Insufficient");
        userBalances[msg.sender] -= amount;
        require(token.transfer(msg.sender, amount), "Transfer failed");
    }
}
